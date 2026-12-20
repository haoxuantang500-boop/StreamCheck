import json
from dataclasses import replace

import pytest

from streamcheck import Case, analyze, compare_runs
from streamcheck.cli import main
from streamcheck.model import compact
from streamcheck.reports import example


def test_real_version_change_and_inference():
    old = analyze(example("kernel-145"))
    new = analyze(example("kernel-146"))
    assert old.version == "1.45.0" and new.version == "1.46.0"
    assert len(old.out.calls) == 1 and len(new.out.calls) == 2
    assert old.out.calls[0]["arguments"] == {"city": "Paris", "zone": "Asia/Tokyo"}
    assert old.signature[0][0] == "POSSIBLE_MERGE"
    lost = old.out.findings[-1]
    assert b"get_time" in old.case.data[lost["source_start"] : lost["source_end"]]
    diff = compare_runs(old, new)
    assert diff["status"] == "resolved" and len(diff["removed"]) == 3 and not diff["added"]
    assert compare_runs(new, old)["status"] == "regression"
    assert compare_runs(new, new)["status"] == "stable"
    assert compare_runs(old, old)["status"] == "persistent"


def test_vllm_rechunk_is_not_a_version_change():
    bad = analyze(example("vllm-truncated"))
    good = analyze(example("vllm-character"))
    with pytest.raises(ValueError, match="boundaries"):
        compare_runs(bad, good)
    diff = compare_runs(bad, good, allow_rechunk=True)
    assert diff["rechunked"] and diff["status"] == "resolved"
    with pytest.raises(ValueError, match="identical input"):
        compare_runs(good, analyze(example("kernel-145")))
    with pytest.raises(ValueError, match="baseline"):
        compare_runs(good, analyze(replace(good.case, expected=[])))
    with pytest.raises(ValueError, match="options"):
        compare_runs(good, analyze(good.case, ignore_ids=True))


def test_cli_diff_exit_status(tmp_path):
    target = tmp_path / "diff.json"
    assert (
        main(
            [
                "diff",
                "kernel-145",
                "kernel-146",
                "--json",
                str(target),
                "--html",
                str(tmp_path / "report.html"),
            ]
        )
        == 0
    )
    assert json.loads(target.read_text())["status"] == "resolved"
    assert main(["diff", "kernel-146", "kernel-145"]) == 1
    assert main(["diff", "vllm-truncated", "vllm-character"]) == 2
    assert main(["diff", "vllm-truncated", "vllm-character", "--allow-rechunk", "--json", "-"]) == 0


def test_possible_merge_requires_disjoint_unique_evidence():
    a = {"name": "left", "arguments": {"x": 1}}
    b = {"name": "right", "arguments": {"y": True}}
    actual = {**a, "arguments": {"x": 1, "y": True}}

    def codes(got, want):
        result = analyze(Case(compact(got).encode(), expected=want))
        return [f["code"] for f in result.out.findings]

    assert "POSSIBLE_MERGE" in codes(actual, [a, b])
    assert "POSSIBLE_MERGE" not in codes(actual, [a, b, b])
    assert "POSSIBLE_MERGE" not in codes(actual, [a, {"name": "right", "arguments": {"y": 1}}])
    assert "POSSIBLE_MERGE" not in codes(a, [a, b])


@pytest.mark.parametrize(
    ("case_id", "city", "span"),
    [("sglang-parallel", "Chicago", (67, 120)), ("sglang-weather", "上海", (72, 128))],
)
def test_source_location_matches_missing_object(case_id, city, span):
    r = analyze(example(case_id))
    assert r.signature == (("MISSING_CALL", 0, 1, None),)
    f = r.out.findings[0]
    assert (f["source_chunk"], f["chunk"], f["evidence"]) == (24, 25, "eof")
    assert (f["source_start"], f["source_end"]) == span
    missing = json.loads(r.case.data[f["source_start"] : f["source_end"]])
    assert missing == {"name": "get_weather", "arguments": {"city": city}}


def test_out_of_order_calls_do_not_trigger_gap():
    from tests.test_wire import chat, sse, tool

    result = analyze(sse(chat(tool(1)), chat(tool(0)), "[DONE]"))
    assert result.ok


def test_malformed_tail_preserves_earlier_frames():
    from tests.test_wire import chat, sse, tool

    case = Case(sse(chat(tool())).data + b"\xe3\x81?")
    for strategy in ("bytes:1", "full", "chars:2"):
        r = analyze(case, strategy)
        assert r.out.calls[0]["name"] == "echo"
        assert r.signature[0][0] == "INVALID_UTF8"


def test_pinned_experiment_all_widths_and_single_cuts():
    from streamcheck.reports import xlam_experiment

    records = xlam_experiment()
    assert len(records) == 114
    widths = {
        int(row["spec"].split(":")[1]): row["entry"]
        for row in records
        if row["spec"].startswith("chars:")
    }
    cuts = {
        int(row["spec"].split(":")[1]): row["entry"]
        for row in records
        if row["spec"].startswith("cuts:")
    }
    assert sorted(widths) == list(range(1, 58)) and sorted(cuts) == list(range(1, 57))
    assert [n for n, item in widths.items() if item["report"]["ok"]] == [
        1,
        2,
        4,
        5,
        7,
        8,
        11,
        14,
        28,
    ]
    for n, item in cuts.items():
        assert item["report"]["findings"][0]["code"] == (
            "MISSING_ARGUMENTS" if n < 23 else "INVALID_ARGUMENTS"
        )
    assert widths[16]["case"]["recording"] == example("vllm-truncated").recording
    assert widths[1]["case"]["recording"] == example("vllm-character").recording
    for row in records:
        saved = row["entry"]
        replay = analyze(Case.from_dict(saved["case"]))
        assert replay.report(bounds=True) == saved["report"]
