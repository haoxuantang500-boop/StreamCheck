"""Incremental SSE / NDJSON framing and provider-specific delta assembly."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from .inspect import Inspector, preview, same
from .locations import Lines, Origin
from .model import (
    MAX_CALLS,
    Case,
    Obj,
    argument_key,
    array,
    compact,
    loads,
    nonnegative,
    obj,
    split_call,
    string,
)


def lines(case: Case, out: Inspector) -> Iterator[tuple[int, str, bool]]:
    """Apply UTF-8 decoding before line splitting, including split BOM and CRLF."""
    buf: list[str] = []
    pos = 0
    cr = False
    for _, _, text in out.plan.decoded(case.data):
        for char in text:
            pos += 1 if ord(char) < 128 else len(char.encode())
            if pos == 3 and char == "\ufeff":
                continue
            after_cr, cr = cr, char == "\r"
            if after_cr and char == "\n":
                continue
            if char in "\r\n":
                yield pos, "".join(buf), True
                buf.clear()
            else:
                buf.append(char)
    if buf:
        yield pos, "".join(buf), False


def frames(case: Case, out: Inspector, kind: str) -> Iterator[tuple[int, str, str, Lines]]:
    event = ""
    data: list[str] = []
    spans: list[tuple[int, int]] = []
    for end, line, terminated in lines(case, out):
        stop = end - int(terminated)
        if kind == "ndjson":
            if line.strip():
                yield end, "", line, ((stop - len(line.encode()), stop),)
        elif line == "":
            if data:
                yield end, event, "\n".join(data), tuple(spans)
            event = ""
            data.clear()
            spans.clear()
        elif not line.startswith(":"):
            field, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if field == "data":
                data.append(value)
                spans.append((stop - len(value.encode()), stop))
            elif field == "event":
                event = value
            elif not terminated and not data:
                out.fail(
                    "INCOMPLETE_FRAME",
                    "framing",
                    end,
                    "The stream ended in the middle of an SSE field",
                )
    if data:
        # WHATWG EventSource does not dispatch a pending event on EOF.
        out.fail(
            "INCOMPLETE_FRAME",
            "framing",
            out.eof,
            "The final SSE frame lacks a blank line and was never dispatched",
        )


class Wire:
    def __init__(self, out: Inspector, kind: str, *, merge: bool = False):
        self.out = out
        self.kind = kind
        self.merge = merge
        self.lines: Lines = ()
        self.done = False
        self.sentinel = False
        self.finished: set[int] = set()
        self.choices: set[int] = set()
        self.blocks: dict[int, str] = {}
        self.started_blocks: set[int] = set()
        self.tool_block_seen = False
        self.pending_empty: set[int] = set()
        self.output_ids: dict[int, str] = {}
        self.item_indices: dict[str, int] = {}
        self.conflicts: set[tuple[int, str]] = set()
        self.snapshots: dict[int, str] = {}
        self.next_index = 0
        self.seen = 0
        self.response_id: str | None = None
        self.final_output: list[Any] | None = None

    def _select(self, provider: str, end: int, identity: str | None = None) -> None:
        if self.out.protocol and self.out.protocol != provider:
            raise ValueError("mixed protocols in one stream")
        self.out.protocol = provider
        if identity is not None:
            string(identity, "response id")
            if self.response_id is not None and self.response_id != identity:
                self.out.fail(
                    "RESPONSE_ID_CHANGED",
                    "protocol",
                    end,
                    "The response ID changed within the stream",
                )
            self.response_id = identity

    def _chat(self, end: int, data: Obj) -> None:
        self._select("openai-chat", end, data.get("id"))
        choices = array(data["choices"], "choices")
        for choice_position, item in enumerate(choices):
            c = obj(item, "choice")
            choice = nonnegative(c.get("index", 0 if len(choices) == 1 else None), "choice")
            self.choices.add(choice)
            if choice in self.finished:
                raise ValueError(f"choice {choice} already finished")
            if "message" in c:
                raise ValueError("non-streaming message in delta stream")
            delta = obj(c.get("delta", {}), "delta")
            tools = delta.get("tool_calls")
            if tools is None:
                tools = []
            legacy = delta.get("function_call") is not None
            if legacy:
                tools = [
                    *array(tools, "tool_calls"),
                    {"index": 0, "function": delta["function_call"]},
                ]
            for position, raw in enumerate(array(tools, "tool_calls")):
                call = obj(raw, "tool call")
                if call.get("index") is None:
                    self.out.fail(
                        "MISSING_INDEX",
                        "protocol",
                        end,
                        "Tool call delta has no index. Cannot assign it to a call.",
                        choice=choice,
                    )
                    continue
                idx = nonnegative(call["index"])
                fn = obj(call.get("function", {}), "function")
                path = (
                    ("function_call",)
                    if legacy and position == len(tools) - 1
                    else ("tool_calls", str(position), "function")
                )
                self.out.delta(
                    end,
                    choice=choice,
                    index=idx,
                    id=call.get("id"),
                    name=fn.get("name"),
                    arguments=fn.get("arguments"),
                    origin=Origin(
                        self.lines, ("choices", str(choice_position), "delta", *path, "arguments")
                    ),
                )
            reason = c.get("finish_reason")
            if reason:
                self.finished.add(choice)
                self.out.event(end, "finish", string(reason, "finish_reason"), choice=choice)
                if reason in ("length", "content_filter", "error"):
                    self.out.fail(
                        "EARLY_FINISH",
                        "protocol",
                        end,
                        f"Response ended early · {reason}",
                        choice=choice,
                    )
                if reason in ("tool_calls", "function_call") and not any(
                    k[0] == choice for k in self.out.slots
                ):
                    self.out.fail(
                        "NO_TOOL_DELTAS",
                        "protocol",
                        end,
                        "The finish reason indicates tool calls, but none arrived",
                        choice=choice,
                    )

    def _ollama(self, end: int, data: Obj) -> None:
        self._select("ollama", end)
        message = obj(data.get("message", {}), "message")
        tools = message.get("tool_calls")
        for position, raw in enumerate(array([] if tools is None else tools, "tool_calls")):
            call = obj(raw, "tool call")
            fn = obj(call.get("function"), "function")
            # Ollama emits whole calls. Missing indices mean NEW calls, even
            # when an earlier call has the same name or argument keys.
            item = split_call(call, nonnegative(fn.get("index", self.next_index)))
            self.next_index = max(item["index"] + 1, self.next_index + 1)
            if self.merge and self.out.slots:
                first = next(iter(self.out.slots))
                slot = self.out.slots[first]
                merged = obj(loads("".join(slot.args)), "arguments")
                merged.update(obj(loads(item["arguments"]), "arguments"))
                slot.args = [compact(merged)]
                slot.end = end
                slot.count += 1
                self.out.dropped[(0, item["index"])] = end
                self.out.event(
                    end,
                    "drop",
                    "Simulation appended arguments to the first call",
                    index=item["index"],
                )
                self.out.fail(
                    "MERGED_CALL",
                    "assembly",
                    end,
                    "The simulated aggregator merged separate calls into one",
                    choice=0,
                    index=first[1],
                )
            else:
                path = ("message", "tool_calls", str(position), "function", argument_key(fn))
                self.out.delta(end, complete=True, origin=Origin(self.lines, path), **item)
        if data.get("done") is True:
            self.done = True
            self.out.event(end, "finish", "done")
            if data.get("done_reason") == "length":
                self.out.fail(
                    "EARLY_FINISH", "protocol", end, "The output reached its length limit"
                )

    def _anthropic(self, end: int, data: Obj, event: str) -> None:
        message = obj(data.get("message", {}), "message") if event == "message_start" else {}
        self._select("anthropic", end, message.get("id"))
        if event == "message_stop":
            self.done = True
            self.out.event(end, "finish", event)
            return
        if event == "message_delta":
            reason = obj(data.get("delta", {}), "delta").get("stop_reason")
            if reason == "tool_use" and not self.tool_block_seen:
                self.out.fail(
                    "NO_TOOL_DELTAS",
                    "protocol",
                    end,
                    "The stop reason indicates a tool call, but no tool block arrived",
                    choice=0,
                )
            if reason in ("max_tokens", "model_context_window_exceeded"):
                self.out.fail("EARLY_FINISH", "protocol", end, f"Response ended early · {reason}")
            return
        if event in ("message_start", "ping"):
            return
        idx = nonnegative(data.get("index"))
        if event == "content_block_start":
            if idx in self.started_blocks:
                raise ValueError("repeated block start")
            block = obj(data.get("content_block"), "content_block")
            typ = string(block.get("type"), "content_block.type")
            self.blocks[idx] = typ
            self.started_blocks.add(idx)
            if typ.endswith("tool_use"):
                self.tool_block_seen = True
            if typ == "tool_use":
                args = obj(block.get("input", {}), "input")
                if not args:
                    self.pending_empty.add(idx)
                self.out.delta(
                    end,
                    index=idx,
                    id=block.get("id"),
                    name=block.get("name"),
                    arguments=compact(args) if args else None,
                    origin=Origin(self.lines, ("content_block", "input")),
                )
        elif event == "content_block_delta":
            if idx not in self.blocks:
                raise ValueError("delta without open block")
            diff = obj(data.get("delta"), "delta")
            if diff.get("type") == "input_json_delta":
                if self.blocks[idx] != "tool_use":
                    raise ValueError("JSON delta outside tool_use")
                arg = string(diff.get("partial_json"), "partial_json")
                if arg:
                    self.pending_empty.discard(idx)
                self.out.delta(
                    end,
                    index=idx,
                    arguments=arg,
                    origin=Origin(self.lines, ("delta", "partial_json")),
                )
            elif self.blocks[idx] == "tool_use":
                raise ValueError("unknown tool_use delta")
        elif event == "content_block_stop":
            if idx not in self.blocks:
                raise ValueError("stop without open block")
            self.blocks.pop(idx)
            if idx in self.pending_empty:
                self.out.delta(end, index=idx, arguments="{}")
                self.pending_empty.remove(idx)
            self.out.event(end, "block_stop", event, index=idx)
        else:
            raise ValueError(f"unsupported content block event {event}")

    def _identity(self, end: int, idx: int, item: Obj, *, argument_event: bool = False) -> None:
        """Enforce identity within a response, independently of the comparison baseline."""
        slot = self.out.slots.get((0, idx))
        fields: list[tuple[str, Any, Any]] = []
        ident = item.get("item_id" if argument_event else "id")
        if ident is not None:
            ident = string(ident, "item id")
            known = self.output_ids.setdefault(idx, ident)
            if known != ident:
                fields.append(("item ID", known, ident))
            elif (owner := self.item_indices.setdefault(ident, idx)) != idx:
                fields.append(("output index", owner, idx))
        if slot is not None:
            if "name" in item and item["name"] != "".join(slot.name):
                fields.append(("name", "".join(slot.name), item["name"]))
            if "call_id" in item and item["call_id"] != slot.ident:
                fields.append(("call ID", slot.ident, item["call_id"]))
        for field, before, after in fields:
            if (idx, field) not in self.conflicts:
                self.conflicts.add((idx, field))
                self.out.fail(
                    "ITEM_MISMATCH",
                    "protocol",
                    end,
                    f"Inconsistent {field} for output item #{idx} within the same response",
                    choice=0,
                    index=idx,
                    expected=preview(before),
                    actual=preview(after),
                )

    def _snapshot(self, end: int, idx: int, value: Any) -> None:
        slot = self.out.slots.get((0, idx))
        args = string(value, "final arguments")
        if self.snapshots.get(idx) == args or (slot is None and idx in self.snapshots):
            return
        self.snapshots[idx] = args
        if slot is None:
            self.out.fail(
                "MISSING_CALL",
                "protocol",
                end,
                "The completion event includes a call missing from the stream",
                choice=0,
                index=idx,
            )
            return
        raw = "".join(slot.args)
        try:
            matches = same(loads(args), loads(raw))
        except ValueError:
            matches = False
        if not matches:
            self.out.fail(
                "SNAPSHOT_MISMATCH",
                "protocol",
                end,
                "The completion snapshot differs from the argument deltas",
                choice=0,
                index=idx,
                expected=args[:180],
                actual=raw[:180],
            )

    def _responses(self, end: int, data: Obj, event: str) -> None:
        self._select("openai-responses", end, data.get("response_id"))
        response = obj(data.get("response", {}), "response")
        self._select("openai-responses", end, response.get("id"))
        if event in (
            "response.completed",
            "response.failed",
            "response.incomplete",
            "response.cancelled",
        ):
            self.done = True
            self.out.event(end, "finish", event)
            if event != "response.completed":
                self.out.fail("EARLY_FINISH", "protocol", end, f"Response ended early · {event}")
            if "output" in response:
                self.final_output = array(response["output"], "output")
                final_indices: set[int] = set()
                for idx, raw in enumerate(self.final_output):
                    item = obj(raw, "item")
                    if item.get("type") == "function_call":
                        final_indices.add(idx)
                        self._identity(end, idx, item)
                        self._snapshot(end, idx, item.get("arguments"))
                for choice, idx in self.out.slots:
                    if idx not in final_indices:
                        self.out.fail(
                            "MISSING_FROM_SNAPSHOT",
                            "protocol",
                            end,
                            f"The final output omits streamed call #{idx}",
                            choice=choice,
                            index=idx,
                        )
            return
        if event in ("response.output_item.added", "response.output_item.done"):
            item = obj(data.get("item"), "item")
            if item.get("type") != "function_call":
                return
            idx = nonnegative(data.get("output_index"))
            self._identity(end, idx, item)
            if event.endswith(".added"):
                if (0, idx) in self.out.slots or idx in self.snapshots:
                    raise ValueError("duplicate or late function_call item")
                self.out.delta(
                    end,
                    index=idx,
                    id=item.get("call_id"),
                    name=item.get("name"),
                    arguments=item.get("arguments"),
                    origin=Origin(self.lines, ("item", "arguments")),
                )
            else:
                self._snapshot(end, idx, item.get("arguments"))
            return
        if event.startswith("response.function_call_arguments."):
            idx = nonnegative(data.get("output_index"))
            self._identity(end, idx, data, argument_event=True)
            if event.endswith(".delta"):
                if (0, idx) not in self.out.slots or idx in self.snapshots:
                    raise ValueError("arguments delta outside active function call")
                self.out.delta(
                    end,
                    index=idx,
                    arguments=string(data.get("delta"), "delta"),
                    origin=Origin(self.lines, ("delta",)),
                )
            elif event.endswith(".done"):
                self._snapshot(end, idx, data.get("arguments"))
            else:
                raise ValueError(f"unknown argument event {event}")

    def _frame(self, end: int, event: str, payload: str) -> None:
        if self.done and not (
            self.out.protocol == "openai-responses"
            and not self.sentinel
            and payload.strip() == "[DONE]"
        ):
            self.out.fail(
                "AFTER_DONE", "protocol", end, "Received data after the stream terminator"
            )
            return
        if payload.strip() == "[DONE]":
            if self.out.protocol not in ("", "openai-chat", "openai-responses"):
                raise ValueError("unexpected [DONE]")
            if self.out.protocol == "openai-responses" and not self.done:
                self.out.fail(
                    "MISSING_TERMINATOR",
                    "protocol",
                    end,
                    "The Responses stream has no completion event",
                )
            self.done = True
            self.sentinel = True
            self.out.event(end, "finish", "[DONE]")
            return
        data = obj(loads(payload), "event")
        self.seen += 1
        kind = string(data.get("type", event), "event type")
        if event and event != "message" and event != kind:
            raise ValueError("event name disagrees with data.type")
        if kind == "error" or data.get("error") is not None:
            self.out.fail(
                "PROVIDER_ERROR",
                "protocol",
                end,
                f"Server error · {compact(data.get('error'))[:240]}",
            )
        elif "choices" in data:
            self._chat(end, data)
        elif kind.startswith("response."):
            self._responses(end, data, kind)
        elif kind.startswith(("content_block_", "message_")) or kind == "ping":
            self._anthropic(end, data, kind)
        elif "message" in data or "done" in data:
            self._ollama(end, data)
        else:
            raise ValueError("unknown streaming event")

    def run(self, case: Case) -> None:
        for end, event, payload, spans in frames(case, self.out, self.kind):
            self.lines = spans
            try:
                self._frame(end, event, payload)
            except (ValueError, RecursionError) as exc:
                self.out.fail("INVALID_FRAME", "framing", end, f"Cannot parse event · {exc}")
            if len(self.started_blocks) + len(self.snapshots) > MAX_CALLS * 2:
                raise ValueError("too many content blocks")
        if not self.seen:
            self.out.fail("EMPTY_STREAM", "framing", self.out.eof, "No events could be parsed")
        if self.blocks:
            self.out.fail(
                "UNCLOSED_BLOCK", "protocol", self.out.eof, "A content block is still open"
            )
        # Chat Completions indices enumerate calls within each choice.
        # Wait for EOF so that out-of-order starts do not trigger false alarms.
        if self.out.protocol == "openai-chat":
            next_index: dict[int, int] = {}
            for choice, index in sorted(self.out.slots):
                want = next_index.get(choice, 0)
                if want != index:
                    self.out.fail(
                        "INDEX_GAP",
                        "protocol",
                        self.out.eof,
                        f"Gap in tool call indices · expected #{want}, received #{index}",
                        choice=choice,
                        index=index,
                    )
                next_index[choice] = index + 1
        if self.kind == "ndjson" and self.choices and self.choices == self.finished:
            self.done = True
        if not self.done:
            self.out.fail(
                "MISSING_TERMINATOR",
                "protocol",
                self.out.eof,
                "Missing stream terminator. The response may be truncated.",
            )
