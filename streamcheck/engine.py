"""Public API: replay a case, compare observable results, shrink a failing partition."""

from __future__ import annotations

import hashlib
from contextlib import suppress
from dataclasses import dataclass, replace
from typing import Any

from . import __version__
from .adapter import Adapter, playback
from .chunks import Plan
from .inspect import Inspector
from .locations import locate_arguments
from .model import Case, Obj, normalize
from .raw import Scanner, batch
from .wire import Wire


@dataclass
class Result:
    case: Case
    plan: Plan
    out: Inspector
    expected: list[Obj] | None
    oracle: str
    engine: str
    version: str
    recording: Obj | None = None
    ignore_ids: bool = False
    require_baseline: bool = False

    @property
    def ok(self) -> bool:
        return not self.out.findings

    @property
    def signature(self) -> tuple[tuple[Any, ...], ...]:
        return tuple(
            (f["code"], f.get("choice"), f.get("index"), f.get("path")) for f in self.out.findings
        )

    def report(self, *, trace: bool = True, bounds: bool = False) -> Obj:
        info: Obj = {
            "name": self.case.name,
            "ok": self.ok,
            "format": self.case.kind,
            "protocol": self.out.protocol,
            "engine": self.engine,
            "version": self.version,
            "oracle": self.oracle,
            "strategy": self.plan.spec,
            "bytes": len(self.case.data),
            "sha256": hashlib.sha256(self.case.data).hexdigest(),
            "chunks": len(self.plan.ends),
            "event_count": self.out.event_count,
            "expected": self.expected,
            "actual": self.out.calls,
            "findings": self.out.findings,
            "issues": self.out.issue_count,
        }
        if self.plan.spec == "cuts":
            info["cuts"] = self.plan.ends[:-1]
        if trace:
            info["events"] = self.out.events
        if bounds:
            info["ends"] = self.plan.ends
        return info

    def reproduction(self) -> Obj:
        """Freeze bytes and cuts. Recorded deltas are inert and replayable without a framework."""
        # Regular multi-megabyte plans can be reconstructed without storing millions of integers.
        compact_plan = (
            self.recording is None and len(self.plan.ends) > 100_000 and self.plan.spec != "cuts"
        )
        case = replace(
            self.case,
            cuts=None if compact_plan else list(self.plan.ends[:-1]),
            strategy=self.plan.spec if compact_plan else "full",
            recording=self.recording,
        )
        if self.case.source.get("category") == "recorded" and (
            not self.recording
            or self.case.cuts != case.cuts
            or self.case.reproduction.get("version", self.version) != self.version
        ):
            category = (
                "recorded"
                if self.recording
                else ("fixture" if case.parser == "native" else "simulation")
            )
            case.source = {**case.source, "category": category}
            case.notes = (
                f"Replayed the same input in {len(self.plan.ends)} "
                f"chunk{'s' if len(self.plan.ends) != 1 else ''} with {self.engine} {self.version}."
            )
        value = case.as_dict()
        value["reproduction"] = {
            "streamcheck": __version__,
            "engine": self.engine,
            "version": self.version,
            "strategy": self.plan.spec,
            "signature": self.signature,
            "ignore_ids": self.ignore_ids,
            "require_baseline": self.require_baseline,
            "sha256": hashlib.sha256(self.case.data).hexdigest(),
        }
        return value


def _wire(case: Case, out: Inspector, merge: bool) -> Wire:
    wire = Wire(out, case.kind, merge=merge)
    wire.run(case)
    if merge and out.protocol != "ollama":
        raise ValueError("merge simulation requires Ollama events")
    return wire


def analyze(
    case: Case,
    strategy: str | None = None,
    *,
    plan: Plan | None = None,
    adapter: Adapter | None = None,
    trace: bool = True,
    ignore_ids: bool = False,
    require_baseline: bool = False,
) -> Result:
    """One fresh parser per attempt. No network, model inference or tool execution."""
    if strategy is not None and plan is not None:
        raise ValueError("choose either a strategy or a plan")
    plan = plan or case.plan(strategy)
    if plan.ends[-1] != len(case.data):
        raise ValueError("plan length does not match input")
    out = Inspector(plan, trace=trace)
    expected = case.expected
    oracle = "explicit" if expected is not None else "none"
    engine, version = "StreamCheck", __version__
    recording = case.recording
    kind = case.kind
    is_wire = kind in ("sse", "ndjson")
    if case.parser == "single" and is_wire:
        raise ValueError("single simulation requires raw model text")
    if case.parser == "merge" and not is_wire:
        raise ValueError("merge simulation requires an Ollama stream")
    if (adapter or recording is not None) and case.parser != "native":
        raise ValueError("cannot mix an adapter recording and fault simulation")
    base = None
    if not is_wire:
        # The independent scanner reports malformed text at its own position.
        with suppress(ValueError, RecursionError):
            base = batch(case.data, kind)
    try:
        if adapter or recording is not None:
            if adapter:
                tools = list(dict.fromkeys(c["name"] for c in (expected or base or [])))
                recording = adapter.invoke(case, plan, tools)
            if recording is None:
                raise ValueError("missing recording")
            actual_base, engine, version = playback(recording, out, case)
            out.protocol = kind
            source = Inspector(plan, trace=False)
            if not is_wire:
                Scanner(kind, source).run(case)
                out.origins = source.origins
                out.starts = source.starts
            else:
                _wire(case, source, False)
                out.protocol = source.protocol or kind
                out.origins = {key: slot.end for key, slot in source.slots.items()}
                if kind == "ndjson":
                    out.starts = {
                        key: case.data.rfind(b"\n", 0, end - 1) + 1
                        for key, end in out.origins.items()
                    }
            for (choice, index), end in out.origins.items():
                out.event(
                    end,
                    "source",
                    "Call received in the stream"
                    if is_wire
                    else "Call object closed in the raw output",
                    choice=choice,
                    index=index,
                )
            if expected is None:
                expected, oracle = actual_base, "adapter-batch"
        elif is_wire:
            wire = _wire(case, out, case.parser == "merge")
            if case.parser == "merge":
                engine = "Simulation · merge"
            if expected is None and wire.final_output is not None:
                try:
                    expected = normalize({"output": wire.final_output})
                    oracle = "final-output"
                except ValueError as exc:
                    out.fail(
                        "INVALID_BASELINE", "protocol", out.eof, f"Invalid final output · {exc}"
                    )
            if expected is None:
                # Tests packetization only. This cannot infer calls missing upstream.
                ref = Inspector(Plan.make(case.data, "full"), trace=False)
                _wire(case, ref, False)
                ref.finish()
                if not ref.findings:
                    expected = normalize(ref.calls)
                    oracle = "wire-replay"
        else:
            if case.parser == "single":
                engine = "Simulation · single"
            Scanner(kind, out, case.parser == "single").run(case)
            if expected is None and base is not None:
                expected, oracle = base, "batch"
    except UnicodeDecodeError as exc:
        out.fail(
            "INVALID_UTF8",
            "decode",
            min(out.eof, exc.start + 1),
            f"Invalid UTF-8 at byte offset {exc.start}",
            offset=exc.start,
        )
    out.finish()
    if expected is None and not out.findings:
        out.fail(
            "INVALID_BASELINE",
            "comparison",
            out.eof,
            "Cannot establish a baseline from the full input",
        )
    if require_baseline and oracle in ("none", "wire-replay"):
        out.fail(
            "BASELINE_REQUIRED",
            "comparison",
            out.eof,
            "Provide a baseline to detect calls omitted upstream",
        )
    if expected is not None:
        out.compare(expected, ignore_ids=ignore_ids, final_snapshot=oracle == "final-output")
    if trace and out.findings and recording is None and case.parser != "merge":
        locate_arguments(case.data, plan, out.findings, out.slots)
    for slot in out.slots.values():
        slot.sources.clear()
    out.events.sort(key=lambda e: e["end"])
    out.findings.sort(key=lambda e: e["end"])
    return Result(
        case, plan, out, expected, oracle, engine, version, recording, ignore_ids, require_baseline
    )


def minimize(
    result: Result, *, adapter: Adapter | None = None, budget: int = 64
) -> tuple[Result, int]:
    """Delta debug only chunk boundaries, preserving the payload and failure identity."""
    if result.ok:
        raise ValueError("only failing inputs have a failure to minimize")
    if result.recording is not None and adapter is None:
        raise ValueError("cannot change recorded cuts without the matching live adapter")
    if not 1 <= budget <= 500:
        raise ValueError("minimization budget must be in 1..500")
    cuts = list(result.plan.ends[:-1])
    size = len(result.case.data)
    attempts = 0
    best = result
    granularity = 1
    while cuts and attempts < budget:
        width = (len(cuts) + granularity - 1) // granularity
        reduced = False
        for start in range(0, len(cuts), width):
            if attempts >= budget:
                break
            subset = cuts[:start] + cuts[start + width :]
            trial = analyze(
                result.case,
                plan=Plan.custom(size, subset),
                adapter=adapter,
                ignore_ids=result.ignore_ids,
                require_baseline=result.require_baseline,
            )
            attempts += 1
            if trial.signature == result.signature:
                best, cuts = trial, subset
                granularity = max(2, granularity - 1)
                reduced = True
                break
        if not reduced:
            if granularity >= len(cuts):
                break
            granularity = min(len(cuts), granularity * 2)
    return best, attempts
