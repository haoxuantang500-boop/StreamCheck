from __future__ import annotations

import base64
import json
from dataclasses import replace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from streamcheck import Case, Plan, analyze, minimize
from streamcheck.chunks import DEFAULT_MATRIX
from streamcheck.model import MAX_DEPTH, MAX_INPUT, compact, loads, normalize
from streamcheck.reports import catalog, example, verify_corpus


def codes(case, *args, **kwargs):
    return [f["code"] for f in analyze(case, *args, **kwargs).out.findings]


def test_verified_corpus():
    results, errors = verify_corpus()
    assert not errors
    assert len(results) == len(catalog()) >= 13
    assert all(r.out.protocol for r in results)
    assert {r.case.source["category"] for r in results} == {"recorded", "fixture", "simulation"}


def test_known_diagnoses():
    result = analyze(example("sglang-weather"))
    assert len(result.plan.ends) == 25
    assert result.plan.spec == "chars:5"
    assert result.out.findings[0]["source_chunk"] == 24
    assert result.out.findings[0]["chunk"] == 25
    assert result.out.findings[0]["evidence"] == "eof"
    assert result.out.calls[0]["arguments"] == {"city": "北京"}
    assert result.expected[1]["arguments"] == {"city": "上海"}
    assert analyze(example("vllm-truncated")).out.calls[0]["raw"] == "{"
    assert analyze(example("vllm-character")).ok


def test_case_reproduction_roundtrip():
    for case in [example(item["id"]) for item in catalog()]:
        original = analyze(case)
        frozen = Case.from_dict(json.loads(json.dumps(original.reproduction())))
        rerun = analyze(frozen)
        assert original.report(bounds=True) == rerun.report(bounds=True)
        assert case.data == frozen.data


@pytest.mark.parametrize("strategy", DEFAULT_MATRIX)
@pytest.mark.parametrize(
    "slug",
    [
        "sglang-parallel",
        "sglang-weather",
        "vllm-truncated",
        "sglang-mixed",
        "hermes-tags",
        "vllm-character",
    ],
)
def test_reference_matches_full_parse(strategy, slug):
    case = example(slug)
    item = replace(
        case, expected=case.recording["batch"] if case.recording else None, recording=None
    )
    result = analyze(item, strategy)
    assert result.ok, result.report()


@pytest.mark.parametrize(
    "spec",
    [
        "chars:0",
        "bytes:-1",
        "random:2",
        "cuts:3,1",
        "x",
        "cuts:1,1",
        "cuts:",
        "cuts:0,1",
        "cuts:4",
        "random:1:-1",
        "chars:9999999999999",
    ],
)
def test_invalid_strategy(spec):
    with pytest.raises(ValueError):
        Plan.make(b"abcd", spec)


def test_utf8_boundaries_and_deterministic_random():
    raw = "A😄京e\u0301".encode()
    assert Plan.make(raw, "char").ends == (1, 5, 8, 9, 11)
    assert Plan.make(raw, "chars:2").ends == (5, 9, 11)
    assert Plan.make(raw, "bytes:4").ends == (4, 8, 11)
    assert Plan.make(raw, "cuts:1,3,8").ends == (1, 3, 8, 11)
    assert Plan.make(raw, "random:3:42") == Plan.make(raw, "random:3:42")
    for strategy in DEFAULT_MATRIX:
        plan = Plan.make(raw, strategy)
        assert "".join(t for _, _, t in plan.decoded(raw)).encode() == raw
        assert plan.locate(len(raw)) == len(plan.ends)


@pytest.mark.parametrize("spec", DEFAULT_MATRIX)
def test_invalid_utf8_has_absolute_byte_offset(spec):
    raw = b'{"name":"f","arguments":{"a":"\xf0\x9f\x91"}}'
    result = analyze(Case(raw), spec)
    assert result.out.findings[0]["code"] == "INVALID_UTF8"
    assert result.out.findings[0]["offset"] == raw.index(b"\xf0")
    value = result.reproduction()
    assert base64.b64decode(value["input_b64"]) == raw
    assert analyze(Case.from_dict(value)).signature == result.signature


@pytest.mark.parametrize(
    "raw,reason",
    [
        (b'[{"name":"a","arguments":{}}', "INCOMPLETE_INPUT"),
        (b'[{"name":"a","arguments":{}},]', "INVALID_INPUT"),
        (b'[{"name":"a","arguments":"{"}]', "INVALID_ARGUMENTS"),
        (b'{"name":"a","arguments":[]}', "INVALID_ARGUMENTS"),
        (b'{"name":"a","arguments":""}', "MISSING_ARGUMENTS"),
        (b'{"name":"a","arguments":"{\\"x\\":1,\\"x\\":2}"}', "INVALID_ARGUMENTS"),
        (b'{"name":"a","arguments":{"x":0,"x":1}}', "INVALID_INPUT"),
        (b'{"name":"a","arguments":{"x":NaN}}', "INVALID_INPUT"),
        (b'{"name":"a","arguments":{"x":1e400}}', "INVALID_INPUT"),
        (b'{"name":"a","arguments":{"x":"\\ud800"}}', "INVALID_INPUT"),
        (b'{"name":"a","arguments":{}]', "INVALID_INPUT"),
        (b'{"name":"a","arguments":{}}junk', "INVALID_INPUT"),
        (b'{"name":"a"}', "INVALID_INPUT"),
        (b'{"name":false,"arguments":{}}', "INVALID_INPUT"),
        (b'{"index":true,"name":"f","arguments":{}}', "INVALID_INPUT"),
        (b'<tool_call>{"name":"f","arguments":{}}', "INCOMPLETE_INPUT"),
        (b'<tool_call>{"name":"f","arguments":{}}</tool_xyz>', "INVALID_INPUT"),
        (b"[TOOL_CALLS] {}", "INVALID_INPUT"),
        (b"<tool_call> [1] </tool_call>", "INVALID_INPUT"),
        (b"{}", "INVALID_INPUT"),
    ],
)
def test_malformed_input_never_passes(raw, reason):
    assert reason in codes(Case(raw), "char")
    assert reason in codes(Case(raw), "full")


def test_empty_calls_and_wrapper_shapes():
    assert analyze(Case(b"[]")).ok
    assert analyze(Case(b'{"role":"assistant","content":"nothing"}')).ok
    for envelope in [
        {"name": "f", "arguments": {}},
        {"tool_calls": [{"function": {"name": "f", "arguments": "{}"}}]},
        {"choices": [{"message": {"function_call": {"name": "f", "arguments": "{}"}}}]},
        {
            "message": {
                "role": "assistant",
                "tool_calls": [{"function": {"name": "f", "arguments": {}}}],
            }
        },
        {"content": [{"type": "tool_use", "name": "f", "input": {}}]},
        {"output": [{"type": "function_call", "name": "f", "arguments": "{}"}]},
    ]:
        result = analyze(Case(compact(envelope).encode()), "bytes:1")
        assert result.ok
        assert result.out.calls[0]["name"] == "f"


def test_case_validation():
    with pytest.raises(ValueError, match="bytes"):
        Case(b"")
    with pytest.raises(ValueError, match="bytes"):
        Case(b"x" * (MAX_INPUT + 1))
    with pytest.raises(ValueError):
        loads("[" * (MAX_DEPTH + 2) + "0" + "]" * (MAX_DEPTH + 2))
    for invalid in [
        {},
        {"schema": "streamcheck/1", "input": "x", "command": "python"},
        {"schema": "streamcheck/1", "input": "a", "input_b64": "YQ=="},
        {"schema": "streamcheck/1", "input_b64": "malformed"},
        {"schema": "streamcheck/1", "input": "x", "format": "unrecognized"},
        {"schema": "streamcheck/1", "input": "x", "parser": "external.py"},
        {"schema": "streamcheck/1", "input": "xx", "cuts": [True]},
        {"schema": "streamcheck/1", "input": "xx", "recording": {}},
    ]:
        with pytest.raises(ValueError):
            Case.from_dict(invalid)
    with pytest.raises(ValueError, match="duplicate expected slot"):
        normalize([{"name": "f", "arguments": {}, "index": 0}] * 2)


def test_reduce_preserves_signature_and_bytes():
    original = analyze(example("single-callback"))
    best, n = minimize(original)
    assert n == 1 and len(best.plan.ends) == 1
    assert best.case.data == original.case.data
    assert best.signature == original.signature
    assert best.out.findings[0]["evidence"] == "discard"
    assert analyze(example("single-callback"), "char").ok
    with pytest.raises(ValueError, match="failing"):
        minimize(analyze(Case(b"[]")))
    with pytest.raises(ValueError, match="recorded"):
        minimize(analyze(example("sglang-weather")))


def test_compare_nested_paths_and_types():
    expected = [{"name": "a", "arguments": {"a/b": {"t~": [True, 2, {}]}, "z": 3}}]
    actual = [{"name": "b", "arguments": {"a/b": {"t~": [1, 0, {}, 1]}, "y": 5}}]
    result = analyze(Case(compact(actual).encode(), expected=expected))
    assert result.signature == (
        ("NAME_MISMATCH", 0, 0, None),
        ("ARGUMENT_TYPE", 0, 0, "/a~1b/t~0/0"),
        ("ARGUMENT_VALUE", 0, 0, "/a~1b/t~0/1"),
        ("EXTRA_ARGUMENT", 0, 0, "/a~1b/t~0/3"),
        ("MISSING_ARGUMENT", 0, 0, "/z"),
        ("EXTRA_ARGUMENT", 0, 0, "/y"),
    )


def test_order_ids_and_extra_calls():
    left = {"name": "f", "arguments": {"a": 1, "b": 2}, "id": "A"}
    right = {"name": "f", "arguments": {"b": 2, "a": 1}, "id": "B"}
    case = Case(compact(right).encode(), expected=[left])
    assert codes(case) == ["ID_MISMATCH"]
    assert analyze(case, ignore_ids=True).ok
    assert codes(Case(compact([left, right]).encode(), expected=[left])) == ["EXTRA_CALL"]
    assert codes(Case(compact([left, left]).encode())) == ["ID_REUSED"]
    assert codes(Case(compact([{**left, "index": 0}, {**right, "index": 0}]).encode())) == [
        "DUPLICATE_CALL"
    ]


def test_all_cuts_preserve_nested_tags_and_escaped_quotes():
    raw = example("hermes-tags")
    for cut in range(1, len(raw.data)):
        assert analyze(raw, f"cuts:{cut}").ok


strings = st.text(st.characters(blacklist_categories=("Cs",)), max_size=12)
scalars = st.none() | st.booleans() | st.integers(-(2**40), 2**40) | strings
values = st.recursive(
    scalars,
    lambda children: (
        st.lists(children, max_size=3) | st.dictionaries(strings, children, max_size=3)
    ),
    max_leaves=9,
)


@given(
    st.lists(st.dictionaries(strings, values, max_size=4), min_size=1, max_size=4),
    st.sampled_from(["json", "mistral", "hermes"]),
    st.integers(1, 20),
    st.integers(0, 999),
    st.booleans(),
)
@settings(max_examples=150, deadline=None)
def test_generated_raw_partitions(args, fmt, width, seed, ascii_only):
    items = [{"name": "f_" + str(i), "arguments": obj} for i, obj in enumerate(args)]
    to_text = json.dumps(items, ensure_ascii=ascii_only)
    if fmt == "mistral":
        to_text = "前缀 [TOOL_CALLS] " + to_text
    elif fmt == "hermes":
        to_text = "".join(
            "<tool_call>" + json.dumps(item, ensure_ascii=ascii_only) + "</tool_call>"
            for item in items
        )
    case = Case(("\ufeff" + to_text).encode(), format=fmt)
    result = analyze(case, f"random:{width}:{seed}")
    assert result.ok
    assert [c["arguments"] for c in result.out.calls] == args


def test_incomplete_second_hermes_tag():
    data = b'<tool_call>{"name":"f","arguments":{}}</tool_call>'
    assert codes(Case(data + b" <tool_ca")) == ["INCOMPLETE_INPUT"]
    assert analyze(Case(data + b" value <")).ok


def test_large_regular_partition_replay_without_giant_cut_list():
    data = b"[" + b" " * 100000 + b"]"
    r = analyze(Case(data), "bytes:1")
    value = r.reproduction()
    assert r.ok and "cuts" not in value and value["strategy"] == "bytes:1"
    assert Case.from_dict(value).plan().ends == r.plan.ends
