"""Explicit, local subprocess adapters. Case files can carry evidence, never commands."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .chunks import Plan
from .inspect import Inspector
from .model import MAX_FILE, Case, Obj, array, compact, loads, nonnegative, normalize, obj, string


def fingerprint(data: bytes, plan: Plan) -> str:
    digest = hashlib.sha256(data)
    digest.update(b"\x00streamcheck-cuts\x00")
    for end in plan.ends:
        digest.update(end.to_bytes(4, "big"))
    return digest.hexdigest()


@dataclass(frozen=True)
class Adapter:
    script: Path
    python: str = sys.executable
    timeout: float = 20.0

    def invoke(self, case: Case, plan: Plan, tools: list[str]) -> Obj:
        if not self.script.is_file():
            raise ValueError(f"adapter script not found: {self.script}")
        if len(plan.ends) > 100_000:
            raise ValueError("external adapter limit is 100,000 chunks per run")
        request = {
            "protocol": 1,
            "format": case.kind,
            "text": case.data.decode("utf-8"),
            "chunks": [chunk for _, _, chunk in plan.decoded(case.data)],
            "ends": plan.ends,
            "tools": tools,
        }
        try:
            process = subprocess.run(
                [self.python, str(self.script.resolve())],
                input=json.dumps(request, ensure_ascii=True).encode(),
                capture_output=True,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError(f"adapter exceeded {self.timeout:g} s timeout") from exc
        if process.returncode != 0:
            detail = process.stderr[-1200:].decode("utf-8", errors="replace").strip()
            raise ValueError(f"adapter exited {process.returncode}: {detail}")
        if len(process.stdout) > MAX_FILE:
            raise ValueError("adapter output too large")
        try:
            output = process.stdout.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("adapter output must be UTF-8 JSON") from exc
        record = obj(loads(output), "adapter result")
        record["fingerprint"] = fingerprint(case.data, plan)
        return record


def playback(record: Obj, out: Inspector, case: Case) -> tuple[list[Obj], str, str]:
    if record.get("fingerprint") != fingerprint(case.data, out.plan):
        raise ValueError("recording does not match input and chunk boundaries")
    engine = string(record.get("engine"), "recording.engine")
    version = string(record.get("version"), "recording.version")
    if not engine.strip() or not version.strip():
        raise ValueError("recording needs a nonempty engine and version")
    batch = normalize(record.get("batch"))
    previous = 0
    for delta in array(record.get("deltas"), "deltas"):
        part = obj(delta, "delta")
        chunk = nonnegative(part.get("chunk"), "delta.chunk")
        if not 1 <= chunk <= len(out.plan.ends) or chunk < previous:
            raise ValueError("deltas require ordered, 1-based chunk numbers inside the recording")
        previous = chunk
        args = part.get("arguments")
        out.delta(
            out.plan.ends[chunk - 1],
            choice=part.get("choice", 0),
            index=nonnegative(part.get("index")),
            id=part.get("id"),
            name=part.get("name"),
            arguments=compact(args) if isinstance(args, dict) else args,
        )
    return batch, engine, version
