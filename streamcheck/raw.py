"""Full-input oracle and an independent incremental scanner for raw model text."""

from __future__ import annotations

from .inspect import Inspector
from .locations import Origin
from .model import (
    DECODER,
    MAX_DEPTH,
    Case,
    Obj,
    argument_key,
    calls_from,
    loads,
    located_calls,
    normalize,
    split_call,
)

OPEN = {"hermes": "<tool_call>", "mistral": "[TOOL_CALLS]"}
CLOSE = "</tool_call>"
WS = " \t\r\n"


def batch(data: bytes, kind: str) -> list[Obj]:
    text = data.decode("utf-8-sig")
    if kind == "json":
        return normalize(loads(text))
    if kind == "mistral":
        _head, sep, tail = text.partition(OPEN[kind])
        if not sep or not tail.lstrip(WS).startswith("["):
            raise ValueError("expected [TOOL_CALLS] and a JSON array")
        return normalize(loads(tail))
    pos = 0
    calls = []
    found = False
    while (start := text.find(OPEN["hermes"], pos)) >= 0:
        found = True
        pos = start + len(OPEN["hermes"])
        while pos < len(text) and text[pos] in WS:
            pos += 1
        value, pos = DECODER.raw_decode(text, pos)
        calls.extend(calls_from(value))
        while pos < len(text) and text[pos] in WS:
            pos += 1
        if not text.startswith(CLOSE, pos):
            raise ValueError("expected </tool_call>")
        pos += len(CLOSE)
    if not found:
        raise ValueError("missing <tool_call>")
    return normalize(calls)


class Scanner:
    """Keep only the current call. Strings, escapes, nesting and tags survive any cut."""

    def __init__(self, kind: str, out: Inspector, single: bool = False):
        self.kind = kind
        self.out = out
        self.single = single
        self.state = "seek" if kind in OPEN else "root"
        self.marker = ""
        self.buffer: list[str] = []
        self.stack: list[str] = []
        self.in_string = self.escape = self.in_array = False
        self.found = False
        self.count = self.last_emit = self.end = self.start = 0

    def _root_done(self) -> None:
        self.state = "close" if self.kind == "hermes" else "done"
        self.marker = ""
        self.in_array = False

    def _emit(self, chunk: int) -> None:
        value = loads("".join(self.buffer))
        self.buffer.clear()
        for path, raw in located_calls(value):
            call = split_call(raw, self.count)
            self.count += 1
            key = call["choice"], call["index"]
            self.out.origins[key] = self.end
            self.out.starts[key] = self.start
            if self.single and self.last_emit == chunk:
                self.out.dropped[key] = self.end
                self.out.event(
                    self.end,
                    "drop",
                    "Simulation dropped a second call in the same chunk",
                    choice=key[0],
                    index=key[1],
                )
                continue
            if "function" in raw:
                path = (*path, "function")
            origin = Origin(
                ((self.start, self.end),), (*path, argument_key(raw.get("function", raw)))
            )
            self.out.delta(self.end, complete=True, origin=origin, **call)
            self.last_emit = chunk
        if self.in_array:
            self.state = "separator"
        else:
            self._root_done()

    def _character(self, s: str, chunk: int) -> None:
        if self.state == "seek":
            marker = OPEN[self.kind]
            self.marker += s
            while self.marker and not marker.startswith(self.marker):
                self.marker = self.marker[1:]
            if self.marker == marker:
                self.state = "root"
                self.found = True
                self.out.event(self.end, "marker", marker)
                self.marker = ""
            return
        if self.state == "object":
            self.buffer.append(s)
            if self.in_string:
                if self.escape:
                    self.escape = False
                elif s == "\\":
                    self.escape = True
                elif s == '"':
                    self.in_string = False
            elif s == '"':
                self.in_string = True
            elif s in "[{":
                self.stack.append("}" if s == "{" else "]")
                if len(self.stack) > MAX_DEPTH:
                    raise ValueError("JSON nesting limit exceeded")
            elif s in "]}":
                if s != self.stack.pop():
                    raise ValueError("mismatched bracket")
                if not self.stack:
                    self._emit(chunk)
            return
        if s in WS and not self.marker:
            return
        if self.state == "close":
            self.marker += s
            if not CLOSE.startswith(self.marker):
                raise ValueError(f"expected {CLOSE}")
            if self.marker == CLOSE:
                self.out.event(self.end, "marker", CLOSE)
                self.marker = ""
                self.state = "seek"
            return
        if self.state == "done":
            raise ValueError("unexpected text after JSON")
        if self.state == "separator":
            if s == ",":
                self.state = "next"
            elif s == "]":
                self._root_done()
            else:
                raise ValueError("expected ',' or ']'")
            return
        if self.state == "root" and s == "[":
            self.in_array = True
            self.state = "first"
            return
        if self.state == "first" and s == "]":
            self._root_done()
            return
        if s != "{" or (self.state == "root" and self.kind == "mistral"):
            raise ValueError("expected a tool-call object or array")
        self.start = self.end - 1
        self.state = "object"
        self.stack = ["}"]
        self.buffer = ["{"]

    def run(self, case: Case) -> None:
        self.out.protocol = self.kind
        try:
            for n, _, text in self.out.plan.decoded(case.data):
                for s in text:
                    self.end += 1 if ord(s) < 128 else len(s.encode())
                    if s == "\ufeff" and self.end == 3:
                        continue
                    self._character(s, n)
            if self.state == "done" or (
                self.kind == "hermes"
                and self.state == "seek"
                and self.found
                and not self.marker.startswith("<tool_")
            ):
                return
            self.out.fail(
                "INCOMPLETE_INPUT",
                "model",
                self.out.eof,
                f"Model output ended in state {self.state} before the call was complete",
            )
        except UnicodeDecodeError:
            raise
        except (ValueError, RecursionError) as exc:
            self.out.fail("INVALID_INPUT", "model", self.end, f"Cannot parse model output · {exc}")
