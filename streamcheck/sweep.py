"""Run one whole-input control and all two-chunk partitions on the same bytes."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from .chunks import Plan
from .engine import Result, analyze
from .model import Case, Obj

MAX_SWEEP_BYTES = 1024


def partitions(case: Case) -> Iterator[Plan]:
    size = len(case.data)
    if size > MAX_SWEEP_BYTES:
        raise ValueError(f"--sweep is limited to {MAX_SWEEP_BYTES} bytes per case")
    yield Plan.make(case.data, "full")
    for offset in range(1, size):
        yield Plan.custom(size, [offset])


def scan(
    case: Case, *, ignore_ids: bool = False, require_baseline: bool = False, trace: bool = False
) -> Iterator[Result]:
    """Replay local inputs with fresh parser state at every offset."""
    if case.recording is not None:
        raise ValueError("Recordings have fixed chunk boundaries. Select a live parser first.")
    for plan in partitions(case):
        yield analyze(
            case, plan=plan, trace=trace, ignore_ids=ignore_ids, require_baseline=require_baseline
        )


def _diagnosis(run: Result) -> Obj:
    codes = list(dict.fromkeys(row[0] for row in run.signature))
    return {"ok": run.ok, "codes": codes, "signature": run.signature}


def summarize(results: Iterable[Result]) -> Obj:
    """Group adjacent offsets by diagnostic signature, excluding the control from counts."""
    runs = iter(results)
    control = next(runs, None)
    if control is None or len(control.plan.ends) != 1:
        raise ValueError("a split scan must begin with a whole-input control")
    size = len(control.case.data)
    bands: list[Obj] = []
    passed = changed = count = 0
    for count, run in enumerate(runs, 1):
        if (
            run.case.data != control.case.data
            or run.plan.ends != (count, size)
            or (run.engine, run.version) != (control.engine, control.version)
        ):
            raise ValueError("expected ordered byte splits from the same input and engine")
        passed += int(run.ok)
        different = run.signature != control.signature
        changed += int(different)
        if bands and bands[-1]["signature"] == run.signature:
            bands[-1]["last"] = count
        else:
            bands.append({"first": count, "last": count, "changed": different, **_diagnosis(run)})
    if count != size - 1:
        raise ValueError("incomplete split scan")
    return {
        "name": control.case.name,
        "engine": control.engine,
        "version": control.version,
        "oracle": control.oracle,
        "bytes": size,
        "control": _diagnosis(control),
        "splits": count,
        "passed": passed,
        "failed": count - passed,
        "changed": changed,
        "bands": bands,
    }


def groups(results: list[Result]) -> Iterator[list[Result]]:
    """Each N-byte input produces N runs, including its control."""
    start = 0
    while start < len(results):
        stop = start + len(results[start].case.data)
        yield results[start:stop]
        start = stop
