"""Opt-in end-to-end verification of bundled evidence against local parser environments."""

from __future__ import annotations

import argparse
from pathlib import Path

from streamcheck import Adapter, analyze
from streamcheck.inspect import same
from streamcheck.reports import example


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pinned", metavar="PYTHON", help="interpreter with the CPU parser dependencies"
    )
    parser.add_argument(
        "--kernel-145", metavar="PYTHON", help="interpreter with Semantic Kernel 1.45.0"
    )
    parser.add_argument(
        "--kernel-146", metavar="PYTHON", help="interpreter with Semantic Kernel 1.46.0"
    )
    args = parser.parse_args()
    if not any(vars(args).values()):
        parser.error("choose at least one installed environment")
    groups = [
        (
            args.pinned,
            "pinned.py",
            (
                "sglang-parallel",
                "sglang-weather",
                "sglang-mixed",
                "vllm-truncated",
                "vllm-character",
            ),
        ),
        (args.kernel_145, "semantic.py", ("kernel-145",)),
        (args.kernel_146, "semantic.py", ("kernel-146",)),
    ]
    failed = 0
    for interpreter, script, slugs in groups:
        if not interpreter:
            continue
        adapter = Adapter(Path(__file__).with_name(script), interpreter, 120)
        for slug in slugs:
            case = example(slug)
            saved = analyze(case)
            fresh = analyze(case, adapter=adapter)
            match = same(saved.recording, fresh.recording) and saved.signature == fresh.signature
            failed += not match
            print(
                f"{'MATCH' if match else 'CHANGED'}  {slug} · {fresh.engine} {fresh.version} · "
                f"chunks={len(fresh.plan.ends)} · calls={len(fresh.out.calls)}"
            )
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
