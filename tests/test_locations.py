"""Assert source bytes independently of JSON ordering, escaping and transport cuts."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest
from hypothesis import example as explicit_example
from hypothesis import given, settings
from hypothesis import strategies as st

from streamcheck import Case, analyze
from streamcheck.chunks import DEFAULT_MATRIX
from streamcheck.model import compact
from streamcheck.reports import example
from tests.events import chat, sse, tool


def baseline(**args):
    return [{"name": "echo", "arguments": args}]


def evidence(result, index=0, kind="value"):
    source = result.out.findings[index]["argument_source"]
    assert source["kind"] == kind
    assert len(source["ranges"]) == source["total_ranges"]
    previous = -1
    parts = []
    for span in source["ranges"]:
        start, end = span["start"], span["end"]
        assert previous <= start < end <= len(result.case.data)
        assert result.plan.locate(start + 1) == span["first_chunk"]
        assert result.plan.locate(end) == span["last_chunk"]
        parts.append(result.case.data[start:end].decode("utf-8"))
        previous = end
    return parts


@pytest.mark.parametrize("strategy", DEFAULT_MATRIX)
def test_same_value_in_an_interleaved_sibling_is_not_selected(strategy):
    case = example("chat-split-value")
    result = analyze(case, strategy)
    assert result.signature == (("ARGUMENT_VALUE", 0, 0, "/items/0/sku"),)
    assert evidence(result) == [r"\"KB-", "14", r"0\""]
    ranges = result.out.findings[0]["argument_source"]["ranges"]
    assert [(s["start"], s["end"]) for s in ranges] == [(128, 133), (364, 366), (464, 467)]
    replay = analyze(Case.from_dict(json.loads(json.dumps(result.reproduction()))))
    assert replay.out.findings == result.out.findings


def test_distinct_chunks_for_source_and_diagnosis():
    result = analyze(example("chat-split-value"))
    finding = result.out.findings[0]
    assert finding["chunk"] == 26
    assert [s["first_chunk"] for s in finding["argument_source"]["ranges"]] == [7, 20, 25]
    assert "argument_source" not in analyze(result.case, trace=False).out.findings[0]


@pytest.mark.parametrize("newline", ["\n", "\r", "\r\n"])
def test_multiline_sse_byte_offsets_and_legacy_function(newline):
    lines = [
        "\ufeff: heartbeat 😄",
        'data: {"choices":[',
        ":no data",
        'data:{"index":3,"delta":{"function_call":',
        r'data: {"name":"echo","arguments":"{\"0\":\"☀\"}"}}}]}',
        "",
        "data: [DONE]",
        "",
        "",
    ]
    expected = [{"choice": 3, "index": 0, "name": "echo", "arguments": {"0": "moon"}}]
    result = analyze(Case(newline.join(lines).encode(), expected=expected), "bytes:1")
    assert result.signature == (("ARGUMENT_VALUE", 3, 0, "/0"),)
    assert evidence(result) == [r"\"☀\""]


def test_explicit_choice_and_physical_tool_positions():
    a = chat(tool(index=1, args='{"q":2}'), tool(index=0, args='{"q":2}'), choice=5)
    a["choices"].insert(0, chat(tool(args='{"q":2}'))["choices"][0])
    expected = [
        {"name": "echo", "choice": choice, "index": index, "arguments": {"q": n}}
        for choice, index, n in [(0, 0, 2), (5, 0, 1), (5, 1, 2)]
    ]
    case = sse(a, "[DONE]", expected=expected)
    result = analyze(case)
    source = result.out.findings[0]["argument_source"]
    assert source["ranges"][0]["start"] == case.data.rindex(b"2}")
    assert evidence(result) == ["2"]


@pytest.mark.parametrize("fmt", ["json", "mistral", "hermes"])
def test_raw_fields_use_lexical_tokens_not_compact_serializations(fmt):
    body = r'{"function": {"name":"echo","arguments" : {"query": [1, {"a/b~": 1.200e+01}], "unexpected" : [ 1, 2 ]}}}'
    body = {
        "json": body,
        "hermes": "☀<tool_call>" + body + "</tool_call> Done",
        "mistral": "☀[TOOL_CALLS] [" + body + "]",
    }[fmt]
    case = Case(body.encode(), expected=baseline(query=[1, {"a/b~": 12}]))
    result = analyze(case, "bytes:1")
    assert result.signature == (
        ("ARGUMENT_TYPE", 0, 0, "/query/1/a~1b~0"),
        ("EXTRA_ARGUMENT", 0, 0, "/unexpected"),
    )
    assert evidence(result) == ["1.200e+01"]
    assert evidence(result, 1) == ["[ 1, 2 ]"]


def test_missing_property_highlights_only_the_parent_close():
    case = sse(
        chat(tool(args='{"a": {"nested": [1] } }')),
        "[DONE]",
        expected=baseline(a={"nested": [1, 2], "other": 3}),
    )
    result = analyze(case)
    assert evidence(result, 0, "parent_close") == ["]"]
    assert evidence(result, 1, "parent_close") == ["}"]
    assert result.out.findings[1]["argument_source"]["ranges"][0]["start"] == case.data.index(
        b"} }"
    )


def test_repeated_missing_property_paths_and_empty_key():
    case = Case(
        b'{"name":"echo","arguments":{"":{"a":7}}}',
        expected=baseline(**{"": {"a": 8, "b": 9, "c": 10}}),
    )
    result = analyze(case)
    assert result.signature[0][-1] == "//a"
    assert evidence(result) == ["7"]
    assert evidence(result, 1, "parent_close") == evidence(result, 2, "parent_close") == ["}"]


@pytest.mark.parametrize(
    ("args", "expected", "kind"),
    [('{"a":#}', "#", "syntax"), ('{"a":', ":", "end"), ('{"a":"hi', r"\"", "syntax")],
)
def test_parse_error_marker(args, expected, kind):
    result = analyze(sse(chat(tool(args=args)), "[DONE]"))
    assert result.out.findings[0]["code"] == "INVALID_ARGUMENTS"
    assert evidence(result, kind=kind) == [expected]


def test_object_and_string_forms_in_multiple_envelopes():
    call = {"name": "echo", "arguments": {"value": "abc"}}
    old = {"name": "echo", "arguments": compact(call["arguments"])}
    variants = [
        ({"choices": [{"message": {"tool_calls": [{"function": old}]}}]}, r"\"abc\""),
        ({"choices": [{"message": {"function_call": old}}]}, r"\"abc\""),
        ({"choices": [{"message": {"tool_calls": None, "function_call": old}}]}, r"\"abc\""),
        ({"message": {"tool_calls": [{"function": call}]}}, '"abc"'),
        ({"output": [{**old, "type": "function_call"}]}, r"\"abc\""),
        ({"content": [{"type": "tool_use", "name": "echo", "input": call["arguments"]}]}, '"abc"'),
        ({"name": "echo", "parameters": {"value": "abc"}}, '"abc"'),
    ]
    for body, token in variants:
        result = analyze(Case(compact(body).encode(), expected=baseline(value="def")))
        assert evidence(result) == [token]


def test_ollama_ndjson_lexical_value_with_bom_and_crlf():
    message = '{"message":{"tool_calls":[{"function":{"name":"echo","arguments":{"v":1.00}}}]}}'
    case = Case(("\ufeff" + message + '\r\n{"done":true}').encode(), expected=baseline(v=1))
    assert evidence(analyze(case)) == ["1.00"]


def test_multiple_data_lines_for_nested_object():
    raw = 'data: {"message":{"tool_calls":[{"function":{"name":"echo","arguments":{"q":[1,\r\ndata:  2]}}}]},"done":true}\r\n\r\n'
    result = analyze(Case(raw.encode(), expected=baseline(q=3)))
    assert evidence(result) == ["[1,", " 2]"]


def test_claude_initial_input_and_later_deltas_are_independent():
    def start(i, initial):
        return {
            "type": "content_block_start",
            "index": i,
            "content_block": {"type": "tool_use", "name": "echo", "input": initial},
        }

    def stop(i):
        return {"type": "content_block_stop", "index": i}

    delta = {
        "type": "content_block_delta",
        "index": 1,
        "delta": {"type": "input_json_delta", "partial_json": '{"x":29}'},
    }
    case = sse(
        start(0, {"x": 27}),
        stop(0),
        start(1, {}),
        delta,
        stop(1),
        {"type": "message_stop"},
        expected=baseline(x=1) * 2,
    )
    result = analyze(case)
    assert evidence(result, 0) == ["27"] and evidence(result, 1) == ["29"]


def test_responses_initial_and_fragment_ranges_remain_separate():
    start = {
        "type": "response.output_item.added",
        "output_index": 0,
        "item": {"type": "function_call", "name": "echo", "arguments": '{"x":2'},
    }
    delta = {"type": "response.function_call_arguments.delta", "output_index": 0, "delta": "9}"}
    result = analyze(sse(start, delta, {"type": "response.completed"}, expected=baseline(x=28)))
    assert evidence(result) == ["2", "9"]


def test_full_trace_beyond_one_page_and_no_invented_recording_provenance():
    value = "v" * 76
    args = compact({"v": value})
    case = sse(
        *(chat(tool(name="echo" if i == 0 else None, args=ch)) for i, ch in enumerate(args)),
        "[DONE]",
        expected=baseline(v="wrong"),
    )
    result = analyze(case)
    assert evidence(result) == [r"\"", *value, r"\""]
    assert result.out.findings[0]["argument_source"]["total_ranges"] == len(value) + 2
    for slug in ("vllm-truncated", "ollama-merge", "kernel-145"):
        assert all("argument_source" not in f for f in analyze(example(slug)).out.findings)


@given(
    st.text(alphabet=st.sampled_from('aé😄☀ /~"\\\t\n\u0301\x00'), max_size=35),
    st.integers(min_value=1, max_value=12),
    st.booleans(),
    st.booleans(),
)
@settings(deadline=None, max_examples=120)
@explicit_example("\\" * 17 + "é😄😄", 1, True, False)
def test_nested_escaping_and_unicode_reconstruct_the_exact_argument(
    value, step, inner_ascii, outer_ascii
):
    token = json.dumps(value, ensure_ascii=inner_ascii)
    args = '{"~a/b":["👩🏼‍💻",' + token + "]}"
    events = [
        json.dumps(
            chat(tool(name="echo" if i == 0 else None, args=args[i : i + step])),
            ensure_ascii=outer_ascii,
        )
        for i in range(0, len(args), step)
    ]
    case = sse(*events, "[DONE]", expected=baseline(**{"~a/b": ["👩🏼‍💻", None]}))
    result = analyze(case, "random:12:66")
    assert result.signature == (("ARGUMENT_TYPE", 0, 0, "/~0a~1b/1"),)
    fragments = evidence(result)
    recovered = "".join(json.loads('"' + p + '"') for p in fragments)
    assert recovered == token
    assert json.loads(recovered) == value
    assert analyze(replace(case, expected=baseline(**{"~a/b": ["👩🏼‍💻", value]}))).ok
