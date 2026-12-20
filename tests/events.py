"""Build synthetic frames for the protocol and standalone browser tests."""

from streamcheck import Case
from streamcheck.model import compact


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
