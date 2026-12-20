"""Trace a JSON field back through argument deltas to bytes in a saved capture.

Only inspect JSON that has already passed the strict decoder. The trace pass does
not infer positions by searching for a value, which may occur in multiple calls.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from typing import TYPE_CHECKING, NamedTuple

from .chunks import Plan
from .model import DECODER, Obj

if TYPE_CHECKING:
    from .inspect import Slot

Span = tuple[int, int]
Path = tuple[str, ...]
Lines = tuple[Span, ...]
_WS = re.compile(r"[ \t\r\n]*")


class Origin(NamedTuple):
    # Each SSE data line contributes one range, with a virtual LF between lines.
    lines: Lines
    path: Path


class _Target(NamedTuple):
    source: Obj
    path: Path
    window: Span


def _select(text: str, paths: set[Path]) -> dict[Path, Span]:
    """Walk requested branches of validated JSON once, retaining character spans."""
    found: dict[Path, Span] = {}
    branches = {path[:i] for path in paths for i in range(len(path))}

    def skip(start: int) -> int:
        match = _WS.match(text, start)
        assert match is not None
        return match.end()

    def visit(start: int, path: Path) -> int:
        if path not in branches:
            _, end = DECODER.raw_decode(text, start)
        else:
            is_object = text[start] == "{"
            end = skip(start + 1)
            index = 0
            while text[end] not in "]}":
                if is_object:
                    key, end = DECODER.raw_decode(text, end)
                    end = skip(skip(end) + 1)  # colon
                else:
                    key = str(index)
                    index += 1
                end = skip(visit(end, (*path, key)))
                if text[end] == ",":
                    end = skip(end + 1)
            end += 1
        if path in paths:
            found[path] = start, end
        return end

    if paths:
        visit(skip(0), ())
    return found


def _offsets(text: str, cuts: Iterable[int], *, quoted: bool) -> dict[int, int]:
    """Map decoded characters to positions inside a JSON string, or to UTF-8 bytes."""
    offsets = {}
    pos = 1 if quoted else 0
    prev = 0
    for cut in sorted(set(cuts)):
        if quoted:
            # The outer string is valid. An escaped high surrogate therefore
            # always has an escaped low surrogate, together one code point.
            while prev < cut:
                stop = pos + cut - prev
                slash = text.find("\\", pos, stop)
                if slash < 0:
                    pos = stop
                    break
                prev += slash - pos + 1
                pos = slash + 2
                if text[slash + 1] == "u":
                    high = text[pos : pos + 2].lower() in ("d8", "d9", "da", "db")
                    pos += 10 if high else 4
        else:
            pos += len(text[prev:cut].encode("utf-8"))
        offsets[cut] = pos
        prev = cut
    return offsets


def _pointer(path: str) -> Path:
    return tuple(k.replace("~1", "/").replace("~0", "~") for k in path.split("/")[1:])


def _targets(raw: str, findings: list[Obj]) -> list[_Target]:
    paths = {}
    for i, finding in enumerate(findings):
        if "path" in finding:
            path = _pointer(finding["path"])
            paths[i] = path[:-1] if finding["code"] == "MISSING_ARGUMENT" else path
    spans = _select(raw, set(paths.values()))
    targets = []
    for i, finding in enumerate(findings):
        path = paths.get(i, ())
        if i in paths and path in spans:
            start, end = spans[path]
            kind = "value"
            if finding["code"] == "MISSING_ARGUMENT":
                # An absent value has no bytes. Show its enclosing delimiter.
                kind, start = "parent_close", end - 1
        elif finding["code"] == "INVALID_ARGUMENTS" and "offset" in finding and raw:
            pos = finding["offset"]
            kind = "syntax" if pos < len(raw) else "end"
            start = min(pos, len(raw) - 1)
            end = start + 1
        else:
            continue
        source: Obj = {"kind": kind, "ranges": [], "total_ranges": 0}
        finding["argument_source"] = source
        targets.append(_Target(source, path, (start, end)))
    return targets


def _add_range(source: Obj, plan: Plan, start: int, end: int) -> None:
    source["ranges"].append(
        {
            "start": start,
            "end": end,
            "first_chunk": plan.locate(start + 1),
            "last_chunk": plan.locate(end),
        }
    )
    source["total_ranges"] = len(source["ranges"])


def _map_frame(data: bytes, plan: Plan, lines: Lines, requests: dict[Path, list[_Target]]) -> None:
    text = b"\n".join(data[start:end] for start, end in lines).decode("utf-8")
    outer = _select(text, set(requests))
    ranges: list[tuple[Obj, int, int]] = []
    for path, targets in requests.items():
        if path not in outer:
            continue
        start, stop = outer[path]
        token = text[start:stop]
        if token.startswith('"'):
            offsets = _offsets(token, (p for t in targets for p in t.window), quoted=True)
            for target in targets:
                lo, hi = target.window
                ranges.append((target.source, start + offsets[lo], start + offsets[hi]))
        else:
            # Object arguments may have different whitespace from the compact
            # value used for assembly. Select fields in the original subtree.
            fields = _select(token, {target.path for target in targets})
            for target in targets:
                if target.path in fields:
                    lo, hi = fields[target.path]
                    if target.source["kind"] == "parent_close":
                        lo = hi - 1
                    ranges.append((target.source, start + lo, start + hi))

    byte = _offsets(text, (n for _, lo, hi in ranges for n in (lo, hi)), quoted=False)
    # Project ranges back onto original bytes, excluding SSE prefixes and
    # transport delimiters even when one JSON value spans several data lines.
    offset = 0
    for first, last in lines:
        limit = offset + last - first
        for source, lo, hi in ranges:
            left, right = max(byte[lo], offset), min(byte[hi], limit)
            if left < right:
                _add_range(source, plan, first + left - offset, first + right - offset)
        offset = limit + 1


def locate_arguments(
    data: bytes, plan: Plan, findings: list[Obj], slots: dict[tuple[int, int], Slot]
) -> None:
    """Attach exact source intervals only when every fragment has a known origin."""
    issues: dict[tuple[int, int], list[Obj]] = defaultdict(list)
    for finding in findings:
        if "path" in finding or finding["code"] == "INVALID_ARGUMENTS":
            issues[finding["choice"], finding["index"]].append(finding)

    frames: dict[int, tuple[Lines, dict[Path, list[_Target]]]] = {}
    for key, group in issues.items():
        slot = slots[key]
        if not slot.sources or len(slot.sources) != len(slot.args):
            continue
        targets = _targets("".join(slot.args), group)
        base = 0
        for part, origin in zip(slot.args, slot.sources, strict=True):
            end = base + len(part)
            for source, path, (lo, hi) in targets:
                if lo < end and hi > base:
                    window = max(lo - base, 0), min(hi, end) - base
                    _, requests = frames.setdefault(origin.lines[0][0], (origin.lines, {}))
                    requests.setdefault(origin.path, []).append(_Target(source, path, window))
            base = end

    for _, (lines, requests) in sorted(frames.items()):
        _map_frame(data, plan, lines, requests)
    for finding in findings:
        if "argument_source" in finding and not finding["argument_source"]["ranges"]:
            del finding["argument_source"]
