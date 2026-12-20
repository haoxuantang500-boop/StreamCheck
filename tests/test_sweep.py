"""End-to-end split scans and exchange between CLI, local server and offline reports."""

import json
import re
from dataclasses import replace
from xml.etree import ElementTree as ET

import pytest

from streamcheck import Case, analyze, scan, summarize
from streamcheck.cli import main
from streamcheck.model import compact
from streamcheck.reports import example, html_report
from streamcheck.server import process
from streamcheck.sweep import groups
from tests.test_cli import cli


def archive(html):
    payload = re.search(r'<script id="archive" type="application/json">(.+?)</script>', html, re.S)
    assert payload
    return json.loads(payload[1])


def test_every_offset_has_one_run_and_bands_are_exact():
    case = example("single-callback")
    results = list(scan(case))
    summary = summarize(results)
    assert not summary["control"]["ok"]
    assert summary["control"]["codes"] == ["MISSING_CALL"]
    assert summary["splits"] == 120
    assert (summary["passed"], summary["failed"], summary["changed"]) == (54, 66, 54)
    assert [(b["first"], b["last"], b["ok"]) for b in summary["bands"]] == [
        (1, 65, False),
        (66, 119, True),
        (120, 120, False),
    ]
    for band in summary["bands"]:
        for n in range(band["first"], band["last"] + 1):
            assert results[n].plan.ends == (n, len(case.data))
            assert results[n].signature == band["signature"]


def test_a_consistent_failure_is_not_boundary_sensitive():
    case = example("chat-split-value")
    actual = summarize(scan(case))
    assert actual["failed"] == len(case.data) - 1
    assert actual["changed"] == 0
    assert len(actual["bands"]) == 1
    assert actual["bands"][0]["signature"] == (("ARGUMENT_VALUE", 0, 0, "/items/0/sku"),)


def test_merge_adjacent_offsets_by_full_signature_including_path():
    case = Case(
        b'{"name":"f","arguments":{"x":2,"y":2}}',
        expected=[{"name": "f", "arguments": {"x": 3, "y": 2}}],
    )
    runs = list(scan(case))
    runs[2].out.findings[0]["path"] = "/y"
    result = summarize(runs)
    assert [b["first"] for b in result["bands"]] == [1, 2, 3]
    assert result["changed"] == 1


def test_utf8_split_count_is_measured_in_bytes():
    case = Case('{"name":"f","arguments":{"snow":"❄️"}}'.encode())
    assert summarize(scan(case))["passed"] == len(case.data) - 1


def test_boundaries_and_rejected_incomplete_runs():
    assert summarize(scan(Case(b"[")))["bands"] == []
    assert summarize(scan(Case(b"[]")))["passed"] == 1
    exact = Case(b"[]" + b" " * 1022)
    assert summarize(scan(exact))["splits"] == 1023
    with pytest.raises(ValueError, match="1024"):
        summarize(scan(replace(exact, data=exact.data + b" ")))
    with pytest.raises(ValueError, match="fixed"):
        summarize(scan(example("sglang-parallel")))
    for cases in ([], [analyze(Case(b"[]"), "char")]):
        with pytest.raises(ValueError, match="control"):
            summarize(cases)
    runs = list(scan(exact))
    with pytest.raises(ValueError, match="incomplete"):
        summarize(runs[:-1])
    for other in (runs[2], replace(runs[1], version="wrong")):
        with pytest.raises(ValueError, match="ordered"):
            summarize([runs[0], other])


def test_multiple_inputs_remain_separate_in_html_and_json(tmp_path):
    dest = tmp_path / "cases.html"
    xml = tmp_path / "scan.xml"
    proc = cli(
        "check",
        "--example",
        "single-callback",
        "--example",
        "hermes-tags",
        "--sweep",
        "--json",
        "-",
        "--html",
        dest,
        "--junit",
        xml,
    )
    assert proc.returncode == 1, proc.stderr
    report = json.loads(proc.stdout)
    assert report["failed"] == 67
    assert report["total"] == 121 + len(example("hermes-tags").data)
    suite = ET.parse(xml).getroot()
    assert int(suite.get("tests")) == report["total"]
    assert "[full]" in suite[0].get("name")
    assert "[cuts:65]" in suite[65].get("name") and suite[65].find("failure") is not None
    assert "[cuts:66]" in suite[66].get("name") and suite[66].find("failure") is None
    data = archive(dest.read_text())
    assert len(data["entries"]) == len(report["scans"]) == 2
    for row, summary in zip(data["entries"], report["scans"], strict=True):
        assert row["scan"]["summary"] == summary
        assert len(row["scan"]["trials"]) == summary["bytes"]
        for i, trial in enumerate(row["scan"]["trials"]):
            assert trial["report"]["bytes"] == summary["bytes"]
            assert trial["case"]["cuts"] == ([] if not i else [i])
            assert analyze(Case.from_dict(trial["case"])).ok == trial["report"]["ok"]


def test_split_http_summary_and_report_agree_with_cli(tmp_path):
    spec = {"case": example("single-callback").as_dict()}
    summary = json.loads(process("/api/sweep", spec))
    data = archive(process("/api/html", {**spec, "scan": True}).decode())
    assert data["entries"][0]["scan"]["summary"] == summary
    path = tmp_path / "scan.json"
    result = cli("check", "--example", "single-callback", "--sweep", "--json", path)
    assert result.returncode == 1
    assert "66–119  PASS" in result.stdout
    assert "120 splits · 54 passed · 66 failed" in result.stdout
    assert "121 runs · 54 passed · 67 with findings" in result.stdout
    assert json.loads(path.read_text())["scans"] == [summary]


def test_http_scan_honors_strict_options_and_size_limits():
    source = example("chat-missing")
    raw = replace(source, expected=None).as_dict()
    strict = {"case": raw, "options": {"require_baseline": True}}
    assert json.loads(process("/api/sweep", strict))["control"]["codes"] == ["BASELINE_REQUIRED"]
    assert json.loads(process("/api/sweep", {"case": raw}))["control"]["ok"]
    with pytest.raises(ValueError, match="fixed"):
        process("/api/sweep", {"case": example("kernel-145").as_dict()})
    with pytest.raises(ValueError, match="1024"):
        process("/api/sweep", {"case": Case(b"x" * 1025).as_dict()})
    with pytest.raises(ValueError, match="64 KiB"):
        process(
            "/api/sweep",
            {
                "case": raw,
                "expectedText": compact([{"name": "f", "arguments": {"a": "x" * 65536}}]),
            },
        )
    with pytest.raises(ValueError, match="too much case data"):
        process("/api/html", {"case": {**raw, "notes": "n" * 80000}, "scan": True})


def test_cli_reference_parser_keeps_recording_baseline(tmp_path):
    case = example("sglang-parallel").as_dict()
    case["recording"]["batch"][1]["arguments"] = '{"city":"Rome"}'
    path = tmp_path / "batch.case.json"
    path.write_text(compact(case))
    proc = cli("check", path, "--parser", "native", "--sweep", "--json", "-")
    data = json.loads(proc.stdout)
    assert proc.returncode == 1
    assert data["failed"] == data["total"]
    assert data["results"][0]["oracle"] == "explicit"
    assert data["scans"][0]["control"]["codes"] == ["ARGUMENT_VALUE"]
    assert data["scans"][0]["changed"] == 0
    assert cli("check", path, "--sweep").returncode == 2


def test_cli_reports_field_origins_without_echoing_the_capture():
    proc = cli("check", "--example", "chat-split-value")
    assert proc.returncode == 1 and "KB-140" not in proc.stdout
    assert "[128, 133) #7 · [364, 366) #20 · [464, 467) #25" in proc.stdout
    assert "@ chunk 26" in proc.stdout
    report = json.loads(cli("check", "--example", "chat-split-value", "--json", "-").stdout)
    assert report["results"][0]["findings"][0]["argument_source"]["total_ranges"] == 3


def test_cli_demo_label_does_not_spread_to_user_files_or_modified_runs(tmp_path):
    dest = tmp_path / "report.html"
    source = tmp_path / "mine.case.json"
    source.write_text(compact(example("chat-missing").as_dict()), encoding="utf-8")
    args = ["check", "--example", "chat-missing", "--html", str(dest)]
    assert main([*args, str(source)]) == 1
    built_in, imported = archive(dest.read_text(encoding="utf-8"))["entries"]
    assert built_in["report"] == imported["report"]
    assert built_in["demo"] == "fixture" and "demo" not in imported
    assert main([*args, "-s", "bytes:1"]) == 1
    assert "demo" not in archive(dest.read_text(encoding="utf-8"))["entries"][0]


def test_one_entry_per_input_with_standalone_split_scans():
    a = list(scan(Case(b"[]"), trace=True))
    b = list(scan(Case(b"[] "), trace=True))
    assert list(groups(a + b)) == [a, b]
    entries = archive(html_report(a + b, sweep=True))["entries"]
    assert len(entries) == 2
    assert [len(e["scan"]["trials"]) for e in entries] == [2, 3]


def test_scan_field_locations_are_independent_of_requested_formats(tmp_path):
    case = Case(
        b'{"name":"f","arguments":{"a":"x"}}',
        expected=[{"name": "f", "arguments": {"a": "y"}}],
    )
    path = tmp_path / "value.case.json"
    path.write_text(compact(case.as_dict()))
    xml, ui, report = (tmp_path / file for file in ("result.xml", "report.html", "result.json"))
    args = ["check", str(path), "--sweep", "--json", str(report)]
    assert main(args) == 1
    first = json.loads(report.read_text())
    assert main([*args, "--junit", str(xml), "--html", str(ui)]) == 1
    assert first == json.loads(report.read_text())
    trials = archive(ui.read_text())["entries"][0]["scan"]["trials"]
    for row, test, trial in zip(first["results"], ET.parse(xml).getroot(), trials, strict=True):
        issue = row["findings"][0]
        assert issue == json.loads(test.findtext("failure"))[0] == trial["report"]["findings"][0]
        interval = issue["argument_source"]["ranges"][0]
        assert case.data[interval["start"] : interval["end"]] == b'"x"'


def test_reference_scan_distinguishes_the_recorded_failure_from_fresh_runs(tmp_path):
    source = analyze(example("sglang-weather"))
    assert not source.ok and source.oracle == "adapter-batch"
    report = tmp_path / "splits.json"
    args = [
        "check",
        "--example",
        "sglang-weather",
        "--parser",
        "native",
        "--require-baseline",
        "--sweep",
        "--quiet",
        "--json",
        str(report),
    ]
    assert main(args) == 0
    data = json.loads(report.read_text())
    assert data["scans"][0]["passed"] == 128
    assert data["scans"][0]["changed"] == 0
    assert len(data["results"]) == 129
    for row in data["results"]:
        assert row["engine"] == "StreamCheck" and row["oracle"] == "explicit"
        assert row["expected"] == source.expected and row["ok"]
