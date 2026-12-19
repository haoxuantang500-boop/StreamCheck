"""Compare two runs only when they answer the same question."""

from __future__ import annotations

from collections import Counter

from .engine import Result
from .inspect import same
from .model import Obj


def compare_runs(left: Result, right: Result, *, allow_rechunk: bool = False) -> Obj:
    if left.case.data != right.case.data or left.case.kind != right.case.kind:
        raise ValueError("comparisons require identical input bytes and format")
    if left.expected is None or not same(left.expected, right.expected):
        raise ValueError("comparisons require the same valid non-streaming baseline")
    if (left.ignore_ids, left.require_baseline) != (right.ignore_ids, right.require_baseline):
        raise ValueError("comparisons require identical check options")
    changed = left.plan.ends != right.plan.ends
    if changed and not allow_rechunk:
        raise ValueError("chunk boundaries differ. Use --allow-rechunk for a partition experiment")
    before, after = Counter(left.signature), Counter(right.signature)
    if right.ok:
        status = "stable" if left.ok else "resolved"
    elif left.ok:
        status = "regression"
    elif before == after:
        status = "persistent"
    else:
        status = "changed"
    return {
        "schema": "streamcheck-diff/1",
        "status": status,
        "rechunked": changed,
        "added": list((after - before).elements()),
        "removed": list((before - after).elements()),
        "before": left.report(trace=False),
        "after": right.report(trace=False),
    }
