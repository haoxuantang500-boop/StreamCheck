from __future__ import annotations

import json
from dataclasses import replace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from streamcheck import Case, analyze
from streamcheck.chunks import DEFAULT_MATRIX
from streamcheck.model import compact
from streamcheck.reports import example


def sse(*events, newline="\n", expected=None):
    raw = "".join(
        "data: " + (event if isinstance(event, str) else compact(event)) + newline * 2
        for event in events
    )
    return Case(raw.encode(), expected=expected)


def chat(*calls, choice=0, reason=None, response_id="r"):
    return {
        "id": response_id,
        "choices": [
            {"index": choice, "delta": {"tool_calls": list(calls)}, "finish_reason": reason}
        ],
    }


def tool(index=0, name="echo", args="{}", id=None):
    return {"index": index, "id": id, "function": {"name": name, "arguments": args}}


def error_codes(case, **kwargs):
    return [f["code"] for f in analyze(case, "bytes:1", **kwargs).out.findings]


@pytest.mark.parametrize("strategy", DEFAULT_MATRIX)
@pytest.mark.parametrize(
    "slug",
    [
        "chat-parallel",
        "chat-missing",
        "chat-drift",
        "claude-unicode",
        "responses-final",
        "ollama-merge",
        "ollama-indexless",
    ],
)
def test_wire_invariant(slug, strategy):
    case = example(slug)
    original = analyze(case)
    result = analyze(case, strategy)
    assert [f[:3] for f in result.signature] == [f[:3] for f in original.signature]
    assert [c["arguments"] for c in result.out.calls] == [
        c["arguments"] for c in original.out.calls
    ]


@pytest.mark.parametrize("nl", ["\n", "\r", "\r\n"])
def test_sse_comments_bom_multiline_and_optional_space(nl):
    lines = [
        "\ufeff:comment",
        "id: 7",
        "retry: 1500",
        "event: message",
        "data:" + '{"choices":[',
        'data: {"index":0,"delta":{"tool_calls":[{"index":0,"function":{"name":"echo","arguments":"{}"}}]}}]}',
        "",
        ":ping",
        "",
        "data: [DONE]",
        "",
        "",
    ]
    raw = nl.join(lines).encode()
    for i in range(1, len(raw)):
        result = analyze(Case(raw), f"cuts:{i}")
        assert result.ok
        assert result.out.calls[0]["arguments"] == {}


def test_wire_baseline_is_honest():
    case = replace(example("chat-missing"), expected=None)
    result = analyze(case)
    assert result.ok and result.oracle == "wire-replay"
    assert error_codes(case, require_baseline=True) == ["BASELINE_REQUIRED"]
    assert error_codes(example("chat-missing"), require_baseline=True) == ["MISSING_CALL"]


def test_interleaved_choices():
    case = sse(
        chat(tool(name="ec", args='{"x":', id="t")),
        chat(tool(name="log", args="{}", id="t"), choice=1),
        chat(tool(name="ho", args="true}")),
        "[DONE]",
    )
    result = analyze(case, "bytes:2")
    assert result.ok
    assert [(c["choice"], c["name"], c["arguments"]) for c in result.out.calls] == [
        (0, "echo", {"x": True}),
        (1, "log", {}),
    ]


def test_strict_chat_identity_and_order():
    assert "ID_CONFLICT" in error_codes(
        sse(chat(tool(args="", id="x")), chat(tool(name="", id="y")), "[DONE]")
    )
    assert "ID_REUSED" in error_codes(sse(chat(tool(0, id="x"), tool(1, id="x")), "[DONE]"))
    assert "MISSING_INDEX" in error_codes(
        sse(chat({"function": {"name": "f", "arguments": "{}"}}), "[DONE]")
    )
    assert "INDEX_GAP" in error_codes(sse(chat(tool(index=1)), "[DONE]"))
    assert "RESPONSE_ID_CHANGED" in error_codes(sse(chat(), chat(response_id="b"), "[DONE]"))
    assert "INVALID_FRAME" in error_codes(sse(chat(tool(), reason="stop"), chat(), "[DONE]"))
    assert "AFTER_DONE" in error_codes(sse(chat(), "[DONE]", chat()))
    assert "NO_TOOL_DELTAS" in error_codes(sse(chat(reason="tool_calls"), "[DONE]"))
    assert "EARLY_FINISH" in error_codes(sse(chat(tool(), reason="length"), "[DONE]"))


def test_text_only_and_usage():
    case = sse(
        {"choices": [{"index": 0, "delta": {"content": "ok"}, "finish_reason": "stop"}]},
        {"choices": [], "usage": {"total_tokens": 100}},
        "[DONE]",
        expected=[],
    )
    assert analyze(case).ok
    assert "MISSING_CALL" in error_codes(replace(case, expected=[{"name": "a", "arguments": {}}]))


def test_partial_and_bad_frames():
    frame = sse(chat(tool()), "[DONE]")
    assert "INCOMPLETE_FRAME" in error_codes(Case(frame.data[:-1]))
    assert "MISSING_TERMINATOR" in error_codes(sse(chat(tool())))
    assert "PROVIDER_ERROR" in error_codes(sse({"error": {"message": "rate limited"}}, "[DONE]"))
    assert "INVALID_FRAME" in error_codes(sse("{bad", "[DONE]"))
    assert "INVALID_FRAME" in error_codes(sse({"choices": "a"}, "[DONE]"))
    assert "EMPTY_STREAM" in error_codes(sse("[DONE]"))
    assert "INVALID_FRAME" in error_codes(sse(chat(tool(args={"not": "str"})), "[DONE]"))
    assert "INVALID_FRAME" in error_codes(sse(chat(tool(index=-1)), "[DONE]"))
    assert "MISSING_NAME" in error_codes(sse(chat(tool(name=None)), "[DONE]"))
    assert "MISSING_ARGUMENTS" in error_codes(sse(chat(tool(args="")), "[DONE]"))
    assert "INVALID_UTF8" in error_codes(Case(b"data: \x80\n\n"))
    assert "INVALID_FRAME" in error_codes(sse(chat(), {"message": {}, "done": True}, "[DONE]"))


def test_chat_ndjson_and_deprecated_single_call():
    records = [
        {"choices": [{"delta": {"function_call": {"name": "x", "arguments": "{}"}}}]},
        {"choices": [{"delta": {}, "finish_reason": "function_call"}]},
    ]
    case = Case("\n".join(compact(r) for r in records).encode())
    result = analyze(case)
    assert result.ok
    assert result.out.calls[0]["name"] == "x" and result.out.protocol == "openai-chat"


def test_claude_empty_input_and_text_block():
    case = sse(
        {"type": "message_start"},
        {"type": "ping"},
        {
            "type": "content_block_start",
            "index": 0,
            "content_block": {"type": "text", "text": "abc"},
        },
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "a"}},
        {"type": "content_block_stop", "index": 0},
        {
            "type": "content_block_start",
            "index": 1,
            "content_block": {"type": "tool_use", "id": "abc", "name": "f", "input": {}},
        },
        {"type": "content_block_stop", "index": 1},
        {"type": "message_stop"},
    )
    full = {
        "content": [
            {"type": "text", "text": "abca"},
            {"type": "tool_use", "id": "abc", "name": "f", "input": {}},
        ]
    }
    result = analyze(replace(case, expected=full))
    assert result.ok
    assert result.out.calls[0]["index"] == 1
    assert result.out.calls[0]["arguments"] == {}


def test_claude_truncation_and_order():
    start = {
        "type": "content_block_start",
        "index": 0,
        "content_block": {"type": "tool_use", "name": "f", "input": {}},
    }
    delta = {
        "type": "content_block_delta",
        "index": 0,
        "delta": {"type": "input_json_delta", "partial_json": "{"},
    }
    stop = {"type": "message_stop"}
    assert "UNCLOSED_BLOCK" in error_codes(sse(start, delta, stop))
    assert "INVALID_ARGUMENTS" in error_codes(
        sse(start, delta, {"type": "content_block_stop", "index": 0}, stop)
    )
    assert "INVALID_FRAME" in error_codes(sse(delta, stop))
    assert "INVALID_FRAME" in error_codes(sse(start, start, stop))
    assert "EARLY_FINISH" in error_codes(
        sse({"type": "message_delta", "delta": {"stop_reason": "max_tokens"}}, stop)
    )


def test_no_delta_repair_from_final_snapshot():
    result = analyze(example("responses-final"))
    assert result.oracle == "final-output"
    assert result.expected[0]["arguments"] == {"city": "Paris"}
    assert result.out.calls[0]["raw"] == '{"city":"Pa'
    assert result.out.calls[0]["arguments"] is None
    assert [x[0] for x in result.signature] == ["INVALID_ARGUMENTS", "SNAPSHOT_MISMATCH"]


def test_responses_lifecycle_and_snapshot():
    item = {"type": "function_call", "id": "fc", "call_id": "c", "name": "echo", "arguments": "{}"}
    start = {
        "type": "response.output_item.added",
        "output_index": 1,
        "item": {**item, "arguments": ""},
    }
    delta = {
        "type": "response.function_call_arguments.delta",
        "output_index": 1,
        "item_id": "fc",
        "delta": "{}",
    }
    done = {
        "type": "response.function_call_arguments.done",
        "output_index": 1,
        "item_id": "fc",
        "arguments": "{}",
    }
    end = {"type": "response.output_item.done", "output_index": 1, "item": item}
    complete = {
        "type": "response.completed",
        "response": {"id": "r", "output": [{"type": "message"}, item]},
    }
    assert analyze(sse(start, delta, done, end, complete)).ok
    assert "ITEM_MISMATCH" in error_codes(
        sse(start, {**delta, "item_id": "x"}, done, end, complete)
    )
    assert "INVALID_FRAME" in error_codes(sse(start, delta, done, delta, complete))
    assert "INVALID_FRAME" in error_codes(sse(delta, complete))
    assert "MISSING_CALL" in error_codes(sse(complete))
    assert "EARLY_FINISH" in error_codes(sse({"type": "response.incomplete"}))


def test_ollama_and_merge():
    result = analyze(example("ollama-merge"))
    assert len(result.out.calls) == 1 and "zone" in result.out.calls[0]["arguments"]
    assert result.out.findings[0]["code"] == "MERGED_CALL"
    records = [
        {"message": {"tool_calls": [{"function": {"index": 0, "name": "f", "arguments": {}}}]}}
    ] * 2
    case = Case("\n".join(compact(line) for line in [*records, {"done": True}]).encode())
    assert "DUPLICATE_CALL" in error_codes(case)


@given(
    st.text(st.characters(blacklist_categories=("Cs",)), max_size=45),
    st.integers(1, 6),
    st.integers(1, 20),
    st.integers(0, 999),
)
@settings(deadline=None, max_examples=100)
def test_independent_nested_fragmentation(text, delta_size, transport_size, seed):
    args = json.dumps({"msg": text}, ensure_ascii=False)
    parts = [args[i : i + delta_size] for i in range(0, len(args), delta_size)]
    chunks = [
        chat(tool(name="echo" if i == 0 else None, args=part)) for i, part in enumerate(parts)
    ]
    case = sse(
        *chunks, "[DONE]", newline="\r\n", expected=[{"name": "echo", "arguments": {"msg": text}}]
    )
    result = analyze(case, f"random:{transport_size}:{seed}")
    assert result.ok, result.report()


def test_responses_done_sentinel_cannot_replace_completed_event():
    start = {
        "type": "response.output_item.added",
        "output_index": 0,
        "item": {"id": "a", "type": "function_call", "arguments": "{}", "name": "echo"},
    }
    assert "MISSING_TERMINATOR" in error_codes(sse(start, "[DONE]"))
    wrong = {
        "type": "response.output_item.done",
        "output_index": 0,
        "item": {"id": "b", "type": "function_call", "arguments": "{}", "name": "echo"},
    }
    assert "ITEM_MISMATCH" in error_codes(sse(start, wrong, {"type": "response.completed"}))
