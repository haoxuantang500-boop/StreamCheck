from __future__ import annotations

import json
import os
import subprocess
import sys
from xml.etree import ElementTree as ET

import pytest
from jsonschema import Draft202012Validator

from streamcheck import Adapter, Case, analyze, minimize
from streamcheck.cli import main
from streamcheck.model import compact
from streamcheck.reports import HERE, catalog, example, export_repro, html_report

ROOT = HERE.parent


def cli(*args, stdin=None, cwd=ROOT):
    return subprocess.run(
        [sys.executable, "-m", "streamcheck", *map(str, args)],
        cwd=cwd,
        input=stdin,
        text=True,
        capture_output=True,
        timeout=20,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
    )


def test_json_schema():
    schema = json.loads((HERE / "case.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for item in catalog():
        case = example(item["id"])
        validator.validate(case.as_dict())
        validator.validate(json.loads(json.dumps(analyze(case).reproduction())))


def test_cli_stdout_json_and_matrix():
    proc = cli("check", "-", "--matrix", "--json", "-", stdin='[{"name":"echo","arguments":{}}]')
    assert proc.returncode == 0 and proc.stderr == ""
    result = json.loads(proc.stdout)
    assert result["total"] == 6 and result["failed"] == 0
    assert result["results"][1]["strategy"] == "chars:1"


def test_cli_baseline_and_reports(tmp_path):
    partial = tmp_path / "a.sse"
    case = example("chat-missing")
    partial.write_bytes(case.data)
    baseline = tmp_path / "full.json"
    baseline.write_text(
        compact(
            {
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": c["name"],
                                        "arguments": compact(c["arguments"]),
                                    }
                                }
                                for c in case.expected
                            ]
                        }
                    }
                ]
            }
        )
    )
    report, xml, html = (tmp_path / name for name in ("data.json", "junit.xml", "report.html"))
    assert main(["check", str(partial)]) == 0
    assert main(["check", str(partial), "--require-baseline"]) == 1
    assert (
        main(
            [
                "check",
                str(partial),
                "--expect",
                str(baseline),
                "--json",
                str(report),
                "--junit",
                str(xml),
                "--html",
                str(html),
            ]
        )
        == 1
    )
    findings = json.loads(report.read_text())["results"][0]["findings"]
    assert findings[0]["code"] == "MISSING_CALL"
    assert ET.parse(xml).getroot().attrib["failures"] == "1"
    assert ET.parse(xml).find("testcase/failure").attrib["type"] == "MISSING_CALL"
    output = html.read_text()
    assert (
        "MISSING_CALL" in output
        and 'src="/app.js"' not in output
        and 'href="/style.css"' not in output
    )


def test_corpus_verification_junit(tmp_path):
    path = tmp_path / "junit.xml"
    assert main(["corpus", "--quiet", "--junit", str(path)]) == 0
    assert int(ET.parse(path).getroot().attrib["tests"]) == len(catalog())
    assert ET.parse(path).getroot().attrib["failures"] == "0"


def test_cli_invalid_usage(tmp_path):
    for args in [
        [],
        [str(tmp_path)],
        [str(tmp_path / "missing")],
        ["--example", "../a"],
        ["--example", "sglang-weather", "--matrix"],
        ["--example", "chat-parallel", "--strategy", "bytes:0"],
        ["--example", "single-callback", "--minimize"],
        ["--example", "chat-parallel", "--record", "miss.json"],
        ["--example", "chat-parallel", "--timeout", "nan"],
        ["--example", "chat-parallel", "--record", str(tmp_path / "out.case.json"), "--matrix"],
    ]:
        assert main(["check", *args]) == 2
    assert cli("check", "-", stdin="").returncode == 2


def test_cli_sweep_and_examples(tmp_path):
    assert main(["examples", "--export", str(tmp_path)]) == 0
    assert main(["examples", "--export", str(tmp_path)]) == 2
    assert len(list(tmp_path.glob("*.case.json"))) == len(catalog())
    assert main(["check", str(tmp_path), "--quiet"]) == 1
    proc = cli("check", "--example", "single-callback", "--sweep", "--json", "-")
    sweep = json.loads(proc.stdout)
    assert proc.returncode == 1 and sweep["total"] == len(example("single-callback").data)
    assert 0 < sweep["failed"] < sweep["total"]
    assert main(["check", "--example", "sglang-weather", "--matrix", "--parser", "native"]) == 0


def test_record_and_replay_and_tamper(tmp_path):
    target = tmp_path / "case.case.json"
    assert main(["check", "--example", "chat-drift", "--record", str(target)]) == 1
    assert main(["replay", str(target)]) == 0
    data = json.loads(target.read_text())
    data["reproduction"]["signature"] = []
    target.write_text(compact(data))
    assert main(["replay", str(target), "--junit", str(tmp_path / "diff.xml")]) == 1
    assert ET.parse(tmp_path / "diff.xml").getroot().attrib["failures"] == "1"


def test_repro_generates_runnable_unittest(tmp_path):
    proc = cli("check", "--example", "single-callback", "--minimize", "--repro", tmp_path)
    assert proc.returncode == 1 and "5 → 1 chunk, 1 trial" in proc.stderr
    assert "1 run · 0 passed · 1 with findings" in proc.stdout
    case = next(tmp_path.glob("*.case.json"))
    assert Case.read(case).cuts == []
    assert cli("replay", case).returncode == 0
    run = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(tmp_path)],
        capture_output=True,
        cwd=ROOT,
        timeout=20,
    )
    assert run.returncode == 0 and b"Ran 1 test" in run.stderr


def test_repro_cannot_overwrite_changed_file(tmp_path):
    result = analyze(example("vllm-truncated"))
    dest = export_repro(result, tmp_path)
    dest.write_text("changed")
    with pytest.raises(ValueError, match="overwrite"):
        export_repro(result, tmp_path)


def test_adapter_subprocess_and_frozen_replay(tmp_path):
    script = tmp_path / "adapter demo.py"
    script.write_text("""import json,sys
r=json.load(sys.stdin)
assert r["protocol"]==1 and "".join(r["chunks"])==r["text"]
assert r["tools"]==["weather"]
call={"name":"weather","arguments":{"msg":"上海"}}
deltas=[] if 2 in r["ends"] else [{"chunk":len(r["chunks"]),"index":0,**call}]
json.dump({"engine":"toy","version":"1.1","batch":[call],"deltas":deltas},sys.stdout)
""")
    case = Case('[{"name":"weather","arguments":{"msg":"上海"}}]'.encode())
    adapter = Adapter(script, timeout=5)
    assert analyze(case, "full", adapter=adapter).ok
    bad = analyze(case, "cuts:1,2,3,10,11", adapter=adapter)
    assert not bad.ok
    small, trials = minimize(bad, adapter=adapter)
    assert small.plan.ends == (2, len(case.data)) and trials > 1
    record = small.reproduction()
    script.unlink()
    assert analyze(Case.from_dict(record)).signature == bad.signature
    record["cuts"] = [3]
    with pytest.raises(ValueError, match="does not match"):
        analyze(Case.from_dict(record))


@pytest.mark.parametrize(
    "source,expected",
    [
        ("import time; time.sleep(3)", "timeout"),
        ('raise SystemExit("test")', "adapter exited"),
        ('print("not json")', "Expecting value"),
        ("import sys; sys.stdout.buffer.write(bytes([255]))", "adapter output must"),
        ('print("{}")', "recording.engine"),
        (
            """print('{"engine":"p","version":"1","batch":[],"deltas":[{"chunk":3}]}')""",
            "chunk numbers",
        ),
    ],
)
def test_unusable_adapter(tmp_path, source, expected):
    path = tmp_path / "adapter.py"
    path.write_text(source)
    with pytest.raises(ValueError, match=expected):
        analyze(Case(b"[]"), adapter=Adapter(path, timeout=0.4 if expected == "timeout" else 5))


def test_static_report_escaping():
    attack = "</script><script>window.bad=1</script>"
    case = Case(compact({"name": attack, "arguments": {}}).encode(), name=attack)
    output = html_report([analyze(case)])
    assert attack not in output
    assert "\\u003c/script" in output
