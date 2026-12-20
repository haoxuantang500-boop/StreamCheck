"""Deterministic byte partitions. A cut k is AFTER the first k bytes."""

from __future__ import annotations

import codecs
import random
from bisect import bisect_left
from collections.abc import Iterator
from dataclasses import dataclass

DEFAULT_MATRIX = ("full", "char", "chars:2", "chars:8", "bytes:1", "random:17:42")


def _number(s: str, minimum: int = 1) -> int:
    if not s.isascii() or not s.isdecimal() or len(s) > 10 or not minimum <= int(s) <= 2**31 - 1:
        raise ValueError(f"invalid chunk parameter {s!r} (expected {minimum}..2147483647)")
    return int(s)


@dataclass(frozen=True)
class Plan:
    spec: str
    ends: tuple[int, ...]  # exclusive ends, including the last byte

    @property
    def label(self) -> str:
        """Show short custom partitions in a form the CLI can replay."""
        if self.spec == "cuts" and len(self.ends) <= 7:
            return "cuts:" + ",".join(str(n) for n in self.ends[:-1])
        return self.spec

    @classmethod
    def custom(cls, size: int, cuts: list[int] | tuple[int, ...]) -> Plan:
        prev = 0
        for cut in cuts:
            if type(cut) is not int or not prev < cut < size:
                raise ValueError("cuts must be increasing interior byte offsets")
            prev = cut
        return cls("cuts" if cuts else "full", (*cuts, size))

    @classmethod
    def make(cls, data: bytes, spec: str) -> Plan:
        size = len(data)
        if spec == "full":
            return cls.custom(size, ())
        if spec == "char":
            spec = "chars:1"
        fields = spec.split(":")
        mode = fields[0]
        if mode == "cuts" and len(fields) == 2:
            return cls.custom(size, [_number(v) for v in fields[1].split(",")])
        if mode in ("bytes", "chars") and len(fields) == 2:
            width = _number(fields[1])
            if mode == "bytes" or data.isascii():
                return cls(spec, (*range(width, size, width), size))
            # UTF-8 continuation bytes never begin a code point. Invalid bytes
            # still reach the strict incremental decoder and get an offset.
            ends = []
            count = 0
            for pos, byte in enumerate(data):
                if byte & 0xC0 != 0x80:
                    if count and count % width == 0:
                        ends.append(pos)
                    count += 1
            return cls(spec, (*ends, size))
        if mode == "random" and len(fields) == 3:
            maximum = _number(fields[1])
            rng = random.Random(_number(fields[2], 0))
            positions = []
            end = 0
            while end < size:
                end += rng.randint(1, maximum)
                if end < size:
                    positions.append(end)
            return cls(spec, (*positions, size))
        raise ValueError(
            f"invalid strategy {spec!r} (full, char, chars:N, bytes:N, random:MAX:SEED, cuts:A,B)"
        )

    def locate(self, end: int) -> int:
        """1-based chunk containing the last byte of a prefix."""
        return min(len(self.ends), bisect_left(self.ends, end) + 1)

    def decoded(self, data: bytes) -> Iterator[tuple[int, int, str]]:
        decoder = codecs.getincrementaldecoder("utf-8")()
        start = 0
        for number, end in enumerate(self.ends, 1):
            try:
                text = decoder.decode(data[start:end], final=number == len(self.ends))
            except UnicodeDecodeError as exc:
                # 'object' contains both carried bytes and the current chunk.
                origin = end - len(exc.object)
                if exc.start:
                    # Preserve valid calls that precede an invalid sequence in the same read.
                    yield number, origin + exc.start, exc.object[: exc.start].decode("utf-8")
                raise UnicodeDecodeError(
                    "utf-8", data, origin + exc.start, origin + exc.end, exc.reason
                ) from exc
            yield number, end, text
            start = end
