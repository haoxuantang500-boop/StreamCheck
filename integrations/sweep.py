"""Regenerate the CPU parser experiment. Run with python -m integrations.sweep."""

from __future__ import annotations

import argparse
from pathlib import Path

from streamcheck import Adapter, analyze
from streamcheck.model import compact
from streamcheck.reports import example, write_text


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinned", required=True, metavar="PYTHON")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    adapter = Adapter(Path(__file__).with_name("pinned.py"), args.pinned)
    case = example("vllm-truncated")
    # Use one independent process per run, including the full callback control.
    specs = [f"chars:{n}" for n in range(1, len(case.data.decode()) + 1)]
    specs += ["full", *(f"cuts:{k}" for k in range(1, len(case.data)))]
    records = []
    for spec in specs:
        result = analyze(case, spec, adapter=adapter, trace=False)
        records.append({"strategy": spec, "recording": result.recording})
    write_text(args.output, "[\n" + ",\n".join(compact(item) for item in records) + "\n]\n")
    print(f"Saved {len(records)} runs to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
