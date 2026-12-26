"""Portable inert cases, self-contained HTML and machine-readable CI output."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree as ET

from . import __version__
from .chunks import Plan
from .engine import Result, analyze
from .inspect import same
from .model import Case, Obj, loads
from .sweep import groups, scan, summarize

HERE = Path(__file__).parent
STATIC = HERE / "static"
EXAMPLES = HERE / "examples"


def catalog() -> list[Obj]:
    return loads((EXAMPLES / "catalog.json").read_text(encoding="utf-8"))


def example(slug: str) -> Case:
    if not any(item["id"] == slug for item in catalog()):
        raise ValueError(f"unknown example {slug!r}")
    case = Case.read(EXAMPLES / f"{slug}.case.json")
    case._example_id = slug
    return case


def dump(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def entry(result: Result, key: str, *, demo: str | None = None) -> Obj:
    """Keep demo labels on the view, separate from the case and its real diagnosis."""
    row: Obj = {"id": key, "case": result.reproduction(), "report": result.report(bounds=True)}
    if demo and not result.ok:
        row["demo"] = demo
    return row


def json_summary(results: list[Result], trace: bool = True) -> Obj:
    return {
        "schema": "streamcheck-report/1",
        "version": __version__,
        "total": len(results),
        "failed": sum(not r.ok for r in results),
        "results": [r.report(trace=trace) for r in results],
    }


def _xml(text: str) -> str:
    return re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\uFFFE\uFFFF]", "�", text)


def junit(results: list[Result], verification_errors: dict[int, str] | None = None) -> str:
    failures = (
        sum(not r.ok for r in results) if verification_errors is None else len(verification_errors)
    )
    root = ET.Element(
        "testsuite",
        name="StreamCheck",
        tests=str(len(results)),
        failures=str(failures),
        errors="0",
        skipped="0",
    )
    for i, r in enumerate(results, 1):
        test = ET.SubElement(
            root,
            "testcase",
            classname=_xml(r.engine),
            name=_xml(f"{r.case.name} [{r.plan.label}] #{i}"),
        )
        if verification_errors is not None:
            if i - 1 in verification_errors:
                failure = ET.SubElement(
                    test, "failure", type="DIAGNOSIS_CHANGED", message="Diagnosis changed"
                )
                failure.text = _xml(verification_errors[i - 1])
            ET.SubElement(test, "system-out").text = _xml(dump(r.out.findings))
        elif not r.ok:
            first = r.out.findings[0]
            failure = ET.SubElement(
                test, "failure", type=first["code"], message=_xml(first["message"])
            )
            failure.text = _xml(dump(r.out.findings))
    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True) + "\n"


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def export_repro(result: Result, directory: Path) -> Path:
    payload = dump(result.reproduction())
    digest = hashlib.sha256(payload.encode()).hexdigest()[:12]
    slug = re.sub("[^a-z0-9]+", "_", result.case.name.lower()).strip("_")[:36] or "stream"
    stem = f"{slug}_{digest}"
    path = directory / (stem + ".case.json")
    script = directory / f"test_{stem}.py"
    source = f'''"""Regression test for StreamCheck's diagnosis. Run with python -m unittest discover."""
import unittest
from pathlib import Path

from streamcheck import Case, analyze


class TestReplay(unittest.TestCase):
    def test_recorded_diagnosis(self):
        case = Case.read(Path(__file__).with_name("{stem}.case.json"))
        result = analyze(case, ignore_ids={result.ignore_ids!r}, require_baseline={result.require_baseline!r})
        self.assertEqual(result.signature, {result.signature!r})


if __name__ == "__main__":
    unittest.main()
'''
    for target, data in ((path, payload), (script, source)):
        if target.exists() and target.read_text(encoding="utf-8") != data:
            raise ValueError(f"refusing to overwrite {target}")
        write_text(target, data)
    return path


def xlam_experiment() -> list[Obj]:
    """Re-assemble real recorded deltas, validating each exact boundary fingerprint."""
    seed = example("vllm-truncated")
    records = loads((EXAMPLES / "xlam-experiment.json").read_text(encoding="utf-8"))
    entries = []
    for i, row in enumerate(records):
        spec = row["strategy"]
        plan = Plan.make(seed.data, spec)
        if spec.startswith("chars:"):
            label = f"{spec.split(':')[1]} char{'s' if spec != 'chars:1' else ''} per chunk"
        elif spec == "full":
            label = "Single chunk"
        else:
            label = f"Split at byte {spec.split(':')[1]}"
        trial = replace(
            seed,
            name=f"xLAM · {label}",
            cuts=list(plan.ends[:-1]),
            recording=row["recording"],
            reproduction={"strategy": plan.spec},
            notes=(
                f"Isolated parser run · {label}. The input is 57 ASCII bytes. "
                "Widths count Unicode characters. Token counts can differ."
            ),
        )
        replay = entry(analyze(trial), f"experiment-{i}", demo="recorded")
        entries.append({"spec": spec, "entry": replay})
    return entries


def dataset(results: list[Result], *, builtin: bool = False) -> Obj:
    library = {item["id"]: item for item in catalog()}
    keys = list(library) if builtin else [f"run-{i}" for i in range(len(results))]
    data: Obj = {
        "version": __version__,
        "entries": [entry(r, k) for r, k in zip(results, keys, strict=True)],
    }
    if any(
        r.recording
        and r.engine == "vLLM · xLAMToolParser"
        and r.version == "v0.34.0"
        and r.case.data == example("vllm-truncated").data
        for r in results
    ):
        data["experiment"] = xlam_experiment()
    trials = {t["entry"]["id"]: t["entry"] for t in data.get("experiment", [])}
    for result, row in zip(results, data["entries"], strict=True):
        ref = result.case._example_id
        if not ref or result.ok:
            continue
        # A reference alone is insufficient. Check the full replay including the
        # baseline, engine, cuts and diagnosis after CLI overrides or a web export.
        if ref in library:
            spec = library[ref]
            if spec["codes"] == [f["code"] for f in result.out.findings] and same(
                row["case"], analyze(example(ref)).reproduction()
            ):
                row["demo"] = spec["category"]
        elif ref in trials and same(row["case"], trials[ref]["case"]):
            row["demo"] = "recorded"
    return data


def _scan_data(runs: list[Result], *, simulation: bool = False) -> Obj:
    return {
        "summary": summarize(runs),
        "trials": [
            entry(run, f"split-{i}", demo="simulation" if simulation else None)
            for i, run in enumerate(runs)
        ],
    }


def demo_data(results: list[Result], *, builtin: bool = False) -> Obj:
    """Include precomputed split trials for the library's fault simulation."""
    data = dataset(results, builtin=builtin)
    for row, result in zip(data["entries"], results, strict=True):
        if result.case.parser == "single" and row.get("demo") == "simulation":
            row["scan"] = _scan_data(list(scan(result.case, trace=True)), simulation=True)
    return data


def html_report(results: list[Result], *, sweep: bool = False, demo: bool = False) -> str:
    """Static reports run without a server, remote fonts, CDNs or network calls."""
    if sweep:
        # One library item per input. Store the individual runs behind the scan.
        batches = list(groups(results))
        data = dataset([batch[0] for batch in batches])
        for row, batch in zip(data["entries"], batches, strict=True):
            row["scan"] = _scan_data(batch)
    elif demo:
        data = demo_data(results)
    else:
        data = dataset(results)
    return render_archive(data)


def render_archive(data: Obj) -> str:
    """Render a self-contained report with inert JSON and embedded assets."""
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = (STATIC / "index.html").read_text(encoding="utf-8")
    css = (STATIC / "style.css").read_text(encoding="utf-8")
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    return (
        template.replace('<link rel="stylesheet" href="/style.css">', f"<style>{css}</style>")
        .replace(
            '<script defer src="/app.js"></script>',
            f'<script id="archive" type="application/json">{payload}</script>',
        )
        .replace("<!-- archive-script -->", f"<script>{js}</script>")
    )


def verify_corpus() -> tuple[list[Result], dict[int, str]]:
    results: list[Result] = []
    errors: dict[int, str] = {}
    for item in catalog():
        result = analyze(example(item["id"]))
        results.append(result)
        codes = [f["code"] for f in result.out.findings]
        if codes != item["codes"]:
            errors[len(results) - 1] = f"{item['id']}: expected {item['codes']}, got {codes}"
    if not results:
        raise ValueError("empty corpus")
    return results, errors
