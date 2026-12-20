"""Accumulate name/argument deltas per (choice, index), then compare JSON trees."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .chunks import Plan
from .locations import Origin
from .model import MAX_CALLS, Obj, compact, loads, nonnegative, obj, string

MAX_FINDINGS = 120
MAX_EVENTS = 4096


@dataclass
class Slot:
    first: int
    end: int
    ident: str | None = None
    name: list[str] = field(default_factory=list)
    args: list[str] = field(default_factory=list)
    sources: list[Origin] = field(default_factory=list)
    count: int = 0


def same(a: Any, b: Any) -> bool:
    # Python equates True and 1, including in nested containers.
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b, strict=True))
    return bool(a == b)


def pointer(path: str, key: Any) -> str:
    return path + "/" + str(key).replace("~", "~0").replace("/", "~1")


def preview(value: Any) -> str:
    s = compact(value)
    return s if len(s) <= 180 else s[:177] + "..."


def json_type(value: Any) -> str:
    return {
        str: "string",
        int: "integer",
        float: "number",
        bool: "boolean",
        list: "array",
        dict: "object",
        type(None): "null",
    }[type(value)]


class Inspector:
    def __init__(self, plan: Plan, *, trace: bool = True):
        self.plan = plan
        self.trace = trace
        self.slots: dict[tuple[int, int], Slot] = {}
        self.ids: dict[tuple[int, str], int] = {}
        self.findings: list[Obj] = []
        self.events: list[Obj] = []
        self.event_count = 0
        self.issue_count = 0
        self.calls: list[Obj] = []
        self.origins: dict[tuple[int, int], int] = {}
        self.starts: dict[tuple[int, int], int] = {}
        self.dropped: dict[tuple[int, int], int] = {}
        self.protocol = ""

    @property
    def eof(self) -> int:
        return self.plan.ends[-1]

    def event(self, end: int, kind: str, detail: str, **fields: Any) -> None:
        self.event_count += 1
        if not self.trace or len(self.events) >= MAX_EVENTS:
            return
        self.events.append(
            {
                "chunk": self.plan.locate(end),
                "end": end,
                "kind": kind,
                "detail": detail[:300],
                **fields,
            }
        )

    def fail(self, code: str, stage: str, end: int, message: str, **fields: Any) -> None:
        self.issue_count += 1
        if len(self.findings) >= MAX_FINDINGS:
            return
        self.findings.append(
            {
                "code": code,
                "stage": stage,
                "end": end,
                "chunk": self.plan.locate(end),
                "message": message[:600],
                **fields,
            }
        )

    def delta(
        self,
        end: int,
        *,
        index: int,
        choice: int = 0,
        name: str | None = None,
        arguments: str | None = None,
        id: str | None = None,
        complete: bool = False,
        origin: Origin | None = None,
    ) -> None:
        key = nonnegative(choice, "choice"), nonnegative(index)
        if name is not None:
            string(name, "name")
        if arguments is not None:
            string(arguments, "arguments delta")
        if id is not None:
            string(id, "id")
        if key not in self.slots and len(self.slots) >= MAX_CALLS:
            raise ValueError("too many tool calls")
        slot = self.slots.setdefault(key, Slot(end, end))
        fields = {"choice": choice, "index": index}
        if complete and slot.count:
            self.fail(
                "DUPLICATE_CALL",
                "assembly",
                end,
                "Received multiple complete calls at the same index",
                **fields,
            )
            return
        if id:
            owner = self.ids.setdefault((choice, id), index)
            if owner != index:
                self.fail(
                    "ID_REUSED",
                    "assembly",
                    end,
                    f"Calls #{owner} and #{index} share an ID",
                    **fields,
                )
            if slot.ident and slot.ident != id:
                self.fail(
                    "ID_CONFLICT",
                    "assembly",
                    end,
                    "The call ID changed at the same index. Check for merged calls.",
                    **fields,
                )
            else:
                slot.ident = id
        if name:
            slot.name.append(name)
        if arguments:
            slot.args.append(arguments)
            if self.trace and origin is not None:
                slot.sources.append(origin)
        slot.end = end
        slot.count += 1
        self.event(
            end,
            "call" if complete else "delta",
            (name or "") + (" " if name and arguments else "") + (arguments or "") or id or "∅",
            **fields,
            name=(name or "")[:180],
            arguments=(arguments or "")[:240],
        )

    def finish(self) -> None:
        for (choice, index), slot in sorted(self.slots.items()):
            name, raw = "".join(slot.name), "".join(slot.args)
            fields = {"choice": choice, "index": index}
            if not name.strip():
                self.fail("MISSING_NAME", "assembly", slot.end, "Missing function name", **fields)
            args = None
            if not raw.strip():
                self.fail(
                    "MISSING_ARGUMENTS",
                    "arguments",
                    slot.end,
                    "No arguments arrived. Use {} for an empty argument object.",
                    **fields,
                )
            else:
                try:
                    args = obj(loads(raw), "arguments")
                except json.JSONDecodeError as exc:
                    self.fail(
                        "INVALID_ARGUMENTS",
                        "arguments",
                        slot.end,
                        f"Invalid argument JSON at character {exc.pos + 1} · {exc.msg}",
                        offset=exc.pos,
                        actual=raw[:240],
                        **fields,
                    )
                except ValueError as exc:
                    self.fail(
                        "INVALID_ARGUMENTS",
                        "arguments",
                        slot.end,
                        f"Invalid argument JSON · {exc}",
                        actual=raw[:240],
                        **fields,
                    )
            self.calls.append(
                {
                    **fields,
                    "id": slot.ident,
                    "name": name,
                    "arguments": args,
                    "raw": raw,
                    "deltas": slot.count,
                    "first_chunk": self.plan.locate(slot.first),
                    "last_chunk": self.plan.locate(slot.end),
                    "end": slot.end,
                }
            )

    def _diff(self, a: Any, b: Any, path: str, end: int, key: tuple[int, int]) -> None:
        if len(self.findings) >= MAX_FINDINGS:
            return
        detail = {"choice": key[0], "index": key[1], "path": path}
        if type(a) is not type(b):
            self.fail(
                "ARGUMENT_TYPE",
                "comparison",
                end,
                f"Argument type changed · {path or '/'} · {json_type(a)} → {json_type(b)}",
                expected=preview(a),
                actual=preview(b),
                **detail,
            )
        elif isinstance(a, (dict, list)):
            left = a if isinstance(a, dict) else dict(enumerate(a))
            right = b if isinstance(b, dict) else dict(enumerate(b))
            for k in [*left, *(x for x in right if x not in left)]:
                if len(self.findings) >= MAX_FINDINGS:
                    break
                sub = pointer(path, k)
                if k not in left:
                    self.fail(
                        "EXTRA_ARGUMENT",
                        "comparison",
                        end,
                        f"Unexpected argument at {sub}",
                        actual=preview(right[k]),
                        **{**detail, "path": sub},
                    )
                elif k not in right:
                    self.fail(
                        "MISSING_ARGUMENT",
                        "comparison",
                        end,
                        f"Missing argument at {sub}",
                        expected=preview(left[k]),
                        **{**detail, "path": sub},
                    )
                else:
                    self._diff(left[k], right[k], sub, end, key)
        elif a != b:
            self.fail(
                "ARGUMENT_VALUE",
                "comparison",
                end,
                f"Argument value changed at {path or '/'}",
                expected=preview(a),
                actual=preview(b),
                **detail,
            )

    def _merges(self, want: dict[tuple[int, int], Obj], got: dict[tuple[int, int], Obj]) -> None:
        """Report only unambiguous disjoint unions, and label them as inference."""
        if len(got) >= len(want) or self.dropped:
            return
        missing: dict[tuple[int, str], list[int]] = {}
        for key, item in want.items():
            if key not in got and item["arguments"]:
                group = (key[0], json.dumps(item["arguments"], sort_keys=True))
                missing.setdefault(group, []).append(key[1])
        for key, item in got.items():
            if key not in want or not item["arguments"] or item["name"] != want[key]["name"]:
                continue
            base = want[key]["arguments"]
            received = item["arguments"]
            if not base.keys() < received.keys() or not all(
                same(received[k], v) for k, v in base.items()
            ):
                continue
            extra = {k: v for k, v in received.items() if k not in base}
            matches = missing.get((key[0], json.dumps(extra, sort_keys=True)), [])
            if len(matches) == 1:
                self.fail(
                    "POSSIBLE_MERGE",
                    "comparison",
                    self.eof,
                    f"Extra fields in call #{key[1]} match the arguments of missing "
                    f"call #{matches[0]}. Check for a merge.",
                    choice=key[0],
                    index=key[1],
                    missing_index=matches[0],
                )

    def compare(
        self, expected: list[Obj], *, ignore_ids: bool = False, final_snapshot: bool = False
    ) -> None:
        want = {(v["choice"], v["index"]): v for v in expected}
        got = {(v["choice"], v["index"]): v for v in self.calls}
        # A completion event can already have established a missing call before EOF.
        missing = {(f["choice"], f["index"]) for f in self.findings if f["code"] == "MISSING_CALL"}
        self._merges(want, got)
        for key, item in want.items():
            fields = {"choice": key[0], "index": key[1]}
            if key not in got:
                if key in missing:
                    continue
                where = self.dropped.get(key, self.eof)
                origin = self.origins.get(key)
                self.fail(
                    "MISSING_CALL",
                    "comparison",
                    where,
                    f"Missing call #{key[1]} · {item['name']}",
                    **fields,
                    expected=preview(item["arguments"]),
                    evidence="discard" if key in self.dropped else "eof",
                    source_chunk=self.plan.locate(origin) if origin else None,
                    source_start=self.starts.get(key),
                    source_end=origin,
                )
                continue
            other = got[key]
            end = other["end"]
            # Responses already checks IDs, names and membership at the final event.
            if (
                not final_snapshot
                and not ignore_ids
                and item.get("id")
                and item["id"] != other.get("id")
            ):
                self.fail(
                    "ID_MISMATCH",
                    "comparison",
                    end,
                    "Call ID differs from the baseline",
                    expected=item["id"],
                    actual=other["id"],
                    **fields,
                )
            if not final_snapshot and item["name"] != other["name"]:
                self.fail(
                    "NAME_MISMATCH",
                    "comparison",
                    end,
                    "Function name differs from the baseline",
                    expected=item["name"],
                    actual=other["name"],
                    **fields,
                )
            if other["arguments"] is not None:
                self._diff(item["arguments"], other["arguments"], "", end, key)
        for key, item in got.items():
            if not final_snapshot and key not in want:
                self.fail(
                    "EXTRA_CALL",
                    "comparison",
                    item["end"],
                    f"Unexpected call · {item['name']}",
                    choice=key[0],
                    index=key[1],
                )
