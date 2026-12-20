"""Cases where a valid-looking final response used to mask a broken stream."""

from __future__ import annotations

from dataclasses import replace

import pytest

from streamcheck import Case, analyze
from streamcheck.model import compact, normalize
from tests.events import chat, sse, tool

ITEM = {
    "type": "function_call",
    "id": "item-0",
    "call_id": "call-0",
    "name": "search",
    "arguments": '{"q":"tea"}',
}


def added(item=ITEM, index=0):
    return {"type": "response.output_item.added", "output_index": index, "item": item}


def completed(*items):
    return {"type": "response.completed", "response": {"id": "r", "output": list(items)}}


def codes(case, **kwargs):
    return [sig[0] for sig in analyze(case, **kwargs).signature]


@pytest.mark.parametrize("field", ["id", "call_id", "name"])
@pytest.mark.parametrize("external", [False, True])
def test_final_item_identity_is_checked_even_with_an_external_baseline(field, external):
    case = sse(
        added(),
        completed({**ITEM, field: "changed"}),
        expected=[ITEM] if external else None,
    )
    assert codes(case, ignore_ids=True) == ["ITEM_MISMATCH"]
    assert codes(case) == ["ITEM_MISMATCH"]
    finding = analyze(case).out.findings[0]
    assert finding["expected"] == compact(ITEM[field])
    assert finding["actual"] == compact("changed")


def test_ignore_ids_relaxes_only_comparisons_across_requests():
    case = sse(added(), completed(ITEM), expected=[{**ITEM, "call_id": "random"}])
    assert codes(case) == ["ID_MISMATCH"]
    assert analyze(case, ignore_ids=True).ok


@pytest.mark.parametrize("outer", ["response.created", "response.in_progress", "response.queued"])
def test_nested_response_identity(outer):
    start = {"type": outer, "response": {"id": "other"}}
    assert codes(sse(start, completed())) == ["RESPONSE_ID_CHANGED"]
    assert analyze(sse({**start, "response": {"id": "r"}}, completed(), "[DONE]")).ok


@pytest.mark.parametrize("external", [False, True])
def test_final_snapshot_omits_a_call(external):
    case = sse(added(), completed(), expected=[ITEM] if external else None)
    assert codes(case) == ["MISSING_FROM_SNAPSHOT"]
    assert codes(sse(added(), completed({"type": "message"}))) == ["MISSING_FROM_SNAPSHOT"]


def test_one_missing_call_is_not_reported_three_times():
    end = {**added(), "type": "response.output_item.done"}
    case = sse(end, completed(ITEM), expected=[ITEM])
    result = analyze(case)
    assert result.signature == (("MISSING_CALL", 0, 0, None),)
    assert result.out.findings[0]["chunk"] < len(result.plan.ends)
    assert codes(replace(case, expected=None)) == ["MISSING_CALL"]
    assert codes(sse(completed(ITEM))) == ["MISSING_CALL"]


def test_item_id_cannot_move_between_output_slots():
    other = {**ITEM, "call_id": "call-1"}
    assert codes(sse(added(), added(other, 1), completed(ITEM, other))) == ["ITEM_MISMATCH"]
    distinct = {**other, "id": "item-1"}
    assert analyze(sse(added(distinct, 1), added(), completed(ITEM, distinct))).ok


def test_late_item_identity_and_done_name_are_checked():
    start = added({k: v for k, v in ITEM.items() if k != "id"})
    done = {
        "type": "response.function_call_arguments.done",
        "output_index": 0,
        "item_id": "other",
        "arguments": ITEM["arguments"],
    }
    assert codes(sse(start, done, completed(ITEM))) == ["ITEM_MISMATCH"]
    wrong = {**done, "item_id": ITEM["id"], "name": "renamed"}
    assert codes(sse(start, wrong, completed(ITEM))) == ["ITEM_MISMATCH"]


def test_completion_cannot_backfill_missing_deltas():
    done = {
        "type": "response.function_call_arguments.done",
        "output_index": 0,
        "item_id": ITEM["id"],
        "arguments": ITEM["arguments"],
    }
    result = analyze(sse(done, added(), completed(ITEM)))
    assert "MISSING_CALL" in [s[0] for s in result.signature]
    assert not result.out.calls


def test_duplicate_terminator_and_valid_responses_trailer():
    assert codes(sse(chat(tool()), "[DONE]", "[DONE]")) == ["AFTER_DONE"]
    assert analyze(sse(added(), completed(ITEM), "[DONE]")).ok
    assert codes(sse(completed(), "[DONE]", "[DONE]")) == ["AFTER_DONE"]


def test_claude_tool_use_stop_without_a_tool():
    stop = {"type": "message_delta", "delta": {"stop_reason": "tool_use"}}
    end = {"type": "message_stop"}
    assert codes(sse(stop, end)) == ["NO_TOOL_DELTAS"]
    begin = {"type": "content_block_start", "index": 0}
    close = {"type": "content_block_stop", "index": 0}
    text = {**begin, "content_block": {"type": "text"}}
    assert codes(sse(text, close, stop, end)) == ["NO_TOOL_DELTAS"]
    server = {**begin, "content_block": {"type": "server_tool_use"}}
    assert analyze(sse(server, close, stop, end)).ok


def test_claude_message_id_and_closed_indices():
    start = {"type": "message_start", "message": {"id": "a"}}
    other = {"type": "message_start", "message": {"id": "b"}}
    end = {"type": "message_stop"}
    assert "RESPONSE_ID_CHANGED" in codes(sse(start, other, end))
    block = {"type": "content_block_start", "index": 0, "content_block": {"type": "text"}}
    close = {"type": "content_block_stop", "index": 0}
    assert "INVALID_FRAME" in codes(sse(start, block, close, block, close, end))


def test_text_only_legacy_baseline_with_null_function_call():
    message = {"role": "assistant", "content": "done", "function_call": None}
    assert normalize({"choices": [{"message": message}]}) == []
    assert normalize({**message, "tool_calls": None}) == []


@pytest.mark.parametrize("modern", [None, []])
def test_empty_modern_field_does_not_hide_a_legacy_function_call(modern):
    fn = {"name": "query", "arguments": '{"id":1}'}
    message = {"role": "assistant", "content": None, "tool_calls": modern, "function_call": fn}
    body = {"choices": [{"index": 0, "message": message}]}
    expected = [{"name": "query", "arguments": {"id": 1}}]
    assert normalize(body) == normalize(expected)
    assert analyze(Case(compact(body).encode(), expected=expected), "bytes:1").ok
    event = {"choices": [{"index": 0, "delta": message, "finish_reason": "function_call"}]}
    assert analyze(sse(event, "[DONE]", expected=body), "bytes:1").ok


def test_bare_cr_ndjson_detection_matches_wire_framing():
    data = "\r".join(compact(line) for line in (chat(tool()), chat(reason="stop"))).encode()
    assert Case(data).kind == "ndjson"
    assert analyze(Case(data), "bytes:1").ok
    assert Case(b'{\r "name":"f",\r "arguments":{}\r}').kind == "json"
