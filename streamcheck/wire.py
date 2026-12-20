"""Incremental SSE / NDJSON framing and provider-specific delta assembly."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from .inspect import Inspector, same
from .model import MAX_CALLS, Case, Obj, array, compact, loads, nonnegative, obj, split_call, string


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


def frames(case: Case, out: Inspector, kind: str) -> Iterator[tuple[int, str, str]]:
    event = ""
    data: list[str] = []
    for end, line, terminated in lines(case, out):
        if kind == "ndjson":
            if line.strip():
                yield end, "", line
        elif line == "":
            if data:
                yield end, event, "\n".join(data)
            event = ""
            data.clear()
        elif not line.startswith(":"):
            field, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if field == "data":
                data.append(value)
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
        self.done = False
        self.finished: set[int] = set()
        self.choices: set[int] = set()
        self.blocks: dict[int, str] = {}
        self.pending_empty: set[int] = set()
        self.output_ids: dict[int, str] = {}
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
        for item in choices:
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
            if delta.get("function_call") is not None:
                tools = [
                    *array(tools, "tool_calls"),
                    {"index": 0, "function": delta["function_call"]},
                ]
            for raw in array(tools, "tool_calls"):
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
                self.out.delta(
                    end,
                    choice=choice,
                    index=idx,
                    id=call.get("id"),
                    name=fn.get("name"),
                    arguments=fn.get("arguments"),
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
        for raw in array([] if tools is None else tools, "tool_calls"):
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
                self.out.delta(end, complete=True, **item)
        if data.get("done") is True:
            self.done = True
            self.out.event(end, "finish", "done")
            if data.get("done_reason") == "length":
                self.out.fail(
                    "EARLY_FINISH", "protocol", end, "The output reached its length limit"
                )

    def _anthropic(self, end: int, data: Obj, event: str) -> None:
        self._select("anthropic", end)
        if event == "message_stop":
            self.done = True
            self.out.event(end, "finish", event)
            return
        if event == "message_delta":
            reason = obj(data.get("delta", {}), "delta").get("stop_reason")
            if reason in ("max_tokens", "model_context_window_exceeded"):
                self.out.fail("EARLY_FINISH", "protocol", end, f"Response ended early · {reason}")
            return
        if event in ("message_start", "ping"):
            return
        idx = nonnegative(data.get("index"))
        if event == "content_block_start":
            if idx in self.blocks:
                raise ValueError("repeated block start")
            block = obj(data.get("content_block"), "content_block")
            typ = string(block.get("type"), "content_block.type")
            self.blocks[idx] = typ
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
                self.out.delta(end, index=idx, arguments=arg)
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

    def _snapshot(self, end: int, idx: int, value: Any) -> None:
        slot = self.out.slots.get((0, idx))
        args = string(value, "final arguments")
        if self.snapshots.get(idx) == args:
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
        if event in (
            "response.completed",
            "response.failed",
            "response.incomplete",
            "response.cancelled",
        ):
            self.done = True
            self.out.event(end, "finish", event)
            response = obj(data.get("response", {}), "response")
            self._select("openai-responses", end, response.get("id"))
            if event != "response.completed":
                self.out.fail("EARLY_FINISH", "protocol", end, f"Response ended early · {event}")
            if "output" in response:
                self.final_output = array(response["output"], "output")
                for idx, raw in enumerate(self.final_output):
                    item = obj(raw, "item")
                    if item.get("type") == "function_call":
                        self._snapshot(end, idx, item.get("arguments"))
            return
        if event in ("response.output_item.added", "response.output_item.done"):
            item = obj(data.get("item"), "item")
            if item.get("type") != "function_call":
                return
            idx = nonnegative(data.get("output_index"))
            if event.endswith(".added"):
                if (0, idx) in self.out.slots:
                    raise ValueError("duplicate function_call item")
                if item.get("id"):
                    self.output_ids[idx] = string(item["id"], "item.id")
                self.out.delta(
                    end,
                    index=idx,
                    id=item.get("call_id"),
                    name=item.get("name"),
                    arguments=item.get("arguments"),
                )
            else:
                self._snapshot(end, idx, item.get("arguments"))
                slot = self.out.slots.get((0, idx))
                if slot and (
                    item.get("name", "".join(slot.name)) != "".join(slot.name)
                    or item.get("call_id", slot.ident) != slot.ident
                    or (
                        idx in self.output_ids
                        and item.get("id", self.output_ids[idx]) != self.output_ids[idx]
                    )
                ):
                    self.out.fail(
                        "ITEM_MISMATCH",
                        "protocol",
                        end,
                        "The call name or ID changed in the completion event",
                        choice=0,
                        index=idx,
                    )
            return
        if event.startswith("response.function_call_arguments."):
            idx = nonnegative(data.get("output_index"))
            if (
                idx in self.output_ids
                and data.get("item_id", self.output_ids[idx]) != self.output_ids[idx]
            ):
                self.out.fail(
                    "ITEM_MISMATCH",
                    "protocol",
                    end,
                    "The argument delta belongs to a different output item",
                    choice=0,
                    index=idx,
                )
            if event.endswith(".delta"):
                if (0, idx) not in self.out.slots or idx in self.snapshots:
                    raise ValueError("arguments delta outside active function call")
                self.out.delta(end, index=idx, arguments=string(data.get("delta"), "delta"))
            elif event.endswith(".done"):
                self._snapshot(end, idx, data.get("arguments"))
            else:
                raise ValueError(f"unknown argument event {event}")

    def _frame(self, end: int, event: str, payload: str) -> None:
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
            self.out.event(end, "finish", "[DONE]")
            return
        if self.done:
            self.out.fail(
                "AFTER_DONE", "protocol", end, "Received data after the stream terminator"
            )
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
        for end, event, payload in frames(case, self.out, self.kind):
            try:
                self._frame(end, event, payload)
            except (ValueError, RecursionError) as exc:
                self.out.fail("INVALID_FRAME", "framing", end, f"Cannot parse event · {exc}")
            if len(self.blocks) + len(self.snapshots) > MAX_CALLS * 2:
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
