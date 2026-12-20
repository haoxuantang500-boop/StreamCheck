"""Wire-independent values, strict JSON, and case interchange."""

from __future__ import annotations

import base64
import json
import math
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .chunks import Plan

Obj = dict[str, Any]
FORMATS = ("auto", "json", "mistral", "hermes", "sse", "ndjson")
PARSERS = ("native", "single", "merge")
MAX_INPUT = 2 * 1024 * 1024
MAX_FILE = 16 * 1024 * 1024
MAX_CALLS = 4096
MAX_DEPTH = 96
SCHEMA = "streamcheck/1"


def _bad_number(s: str) -> float:
    raise ValueError(f"invalid JSON number: {s}")


def _float(s: str) -> float:
    value = float(s)
    if not math.isfinite(value):
        return _bad_number(s)
    return value


def _unique(items: list[tuple[str, Any]]) -> Obj:
    result: Obj = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key[:80]!r}")
        result[key] = value
    return result


DECODER = json.JSONDecoder(
    object_pairs_hook=_unique, parse_constant=_bad_number, parse_float=_float
)


def validate_tree(value: Any, depth: int = 0) -> None:
    if depth > MAX_DEPTH:
        raise ValueError(f"JSON exceeds {MAX_DEPTH} levels")
    if isinstance(value, dict):
        for key, child in value.items():
            validate_tree(key, depth + 1)
            validate_tree(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            validate_tree(child, depth + 1)
    elif isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("unpaired surrogate in JSON string") from exc


def loads(text: str, *, allow_fragments: bool = False) -> Any:
    try:
        result = DECODER.decode(text)
        if not allow_fragments:
            validate_tree(result)
        return result
    except RecursionError as exc:
        raise ValueError("JSON nesting limit exceeded") from exc


def compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def nonnegative(value: Any, what: str = "index") -> int:
    if type(value) is not int or not 0 <= value <= 2**31 - 1:
        raise ValueError(f"{what} must be a non-negative integer")
    return value


def array(value: Any, what: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{what} must be a list")
    return value


def obj(value: Any, what: str) -> Obj:
    if not isinstance(value, dict):
        raise ValueError(f"{what} must be an object")
    return value


def string(value: Any, what: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{what} must be a string")
    return value


def located_calls(value: Any, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], Obj]]:
    """Flatten non-streaming envelopes, preserving both source paths and native indices."""
    if isinstance(value, list):
        for i, v in enumerate(value):
            yield (*path, str(i)), obj(v, "call")
        return
    root = obj(value, "tool calls")
    if "choices" in root:
        for i, item in enumerate(array(root["choices"], "choices")):
            choice = obj(item, "choice")
            message = obj(choice.get("message"), "choice.message")
            if "tool_calls" not in message and "function_call" not in message:
                continue
            nested = located_calls(message, (*path, "choices", str(i), "message"))
            for j, (location, call) in enumerate(nested):
                yield (
                    location,
                    {**call, "choice": choice.get("index", i), "index": call.get("index", j)},
                )
    elif "message" in root and isinstance(root["message"], dict):
        yield from located_calls(root["message"], (*path, "message"))
    elif "tool_calls" in root or "function_call" in root:
        # Some serializers include an empty modern field on legacy messages.
        tools = root.get("tool_calls")
        if tools is not None and array(tools, "tool_calls"):
            yield from located_calls(tools, (*path, "tool_calls"))
        elif root.get("function_call") is not None:
            yield (*path, "function_call"), obj(root["function_call"], "function_call")
    elif "output" in root and isinstance(root["output"], list):
        for i, entry in enumerate(root["output"]):
            if obj(entry, "output item").get("type") == "function_call":
                yield (*path, "output", str(i)), {**entry, "index": i, "id": entry.get("call_id")}
    elif "content" in root and isinstance(root["content"], list):
        for i, block in enumerate(root["content"]):
            if obj(block, "content block").get("type") == "tool_use":
                yield (*path, "content", str(i)), {**block, "index": i}
    elif "name" in root or "function" in root:
        yield path, root
    elif root.get("role") != "assistant" or "content" not in root:
        raise ValueError("expected a tool call, call array or non-streaming response")


def calls_from(value: Any) -> list[Obj]:
    return [call for _, call in located_calls(value)]


def argument_key(fn: Obj) -> str:
    if "arguments" in fn:
        return "arguments"
    return "input" if "input" in fn else "parameters"


def split_call(call: Obj, default_index: int) -> Obj:
    fn = obj(call.get("function", call), "function")
    params = fn.get(argument_key(fn))
    if params is None:
        raise ValueError("missing arguments")
    name = string(fn.get("name"), "name")
    if not name.strip():
        raise ValueError("empty tool name")
    ident = call.get("call_id", call.get("id"))
    if ident is not None:
        string(ident, "id")
    return {
        "choice": nonnegative(call.get("choice", 0), "choice"),
        "index": nonnegative(call.get("index", default_index)),
        "id": ident,
        "name": name,
        "arguments": params if isinstance(params, str) else compact(params),
    }


def normalize(value: Any) -> list[Obj]:
    """Validate an independent oracle. A broken oracle must never look like a pass."""
    seen: set[tuple[int, int]] = set()
    ids: set[tuple[int, str]] = set()
    result = []
    for n, call in enumerate(calls_from(value)):
        if n >= MAX_CALLS:
            raise ValueError("too many expected calls")
        item = split_call(call, n)
        key = (item["choice"], item["index"])
        if key in seen:
            raise ValueError(f"duplicate expected slot {key}")
        seen.add(key)
        if item["id"]:
            if (key[0], item["id"]) in ids:
                raise ValueError(f"duplicate expected call id {item['id']}")
            ids.add((key[0], item["id"]))
        item["arguments"] = obj(loads(item["arguments"]), "arguments")
        result.append(item)
    return sorted(result, key=lambda v: (v["choice"], v["index"]))


def detect(data: bytes) -> str:
    data = data.removeprefix(b"\xef\xbb\xbf").lstrip()
    if data.startswith((b"data:", b"event:", b":", b"id:", b"retry:")):
        return "sse"
    if data.startswith(b"[TOOL_CALLS]"):
        return "mistral"
    if data.startswith((b"[", b"{")):
        first = data.split(b"\n", 1)[0].split(b"\r", 1)[0].strip()
        if first.startswith(b"{"):
            try:
                first_obj = json.loads(first)
            except (ValueError, RecursionError):
                pass
            else:
                if isinstance(first_obj, dict) and (
                    data[len(first) :].strip()
                    or "done" in first_obj
                    or first_obj.get("object") == "chat.completion.chunk"
                    or str(first_obj.get("type", "")).startswith(
                        ("response.", "message_", "content_block_")
                    )
                    or (
                        isinstance(first_obj.get("choices"), list)
                        and any(isinstance(c, dict) and "delta" in c for c in first_obj["choices"])
                    )
                ):
                    return "ndjson"
        return "json"
    if b"[TOOL_CALLS]" in data:
        return "mistral"
    if b"<tool_call>" in data:
        return "hermes"
    return "json"


@dataclass
class Case:
    data: bytes
    name: str = "untitled"
    format: str = "auto"
    expected: list[Obj] | None = None
    parser: str = "native"
    strategy: str = "chars:8"
    cuts: list[int] | None = None
    notes: str = ""
    source: Obj = field(default_factory=dict)
    recording: Obj | None = None
    reproduction: Obj = field(default_factory=dict)
    # In-memory origin for the UI. Imported case files cannot set this field.
    _example_id: str | None = field(default=None, repr=False, compare=False, kw_only=True)

    def __post_init__(self) -> None:
        if not isinstance(self.data, bytes) or not 0 < len(self.data) <= MAX_INPUT:
            raise ValueError(f"input must contain 1..{MAX_INPUT} bytes")
        if self.format not in FORMATS or self.parser not in PARSERS:
            raise ValueError("unsupported format or parser")
        if not string(self.name, "name").strip() or len(self.name) > 200:
            raise ValueError("case name must be 1..200 characters")
        string(self.notes, "notes")
        string(self.strategy, "strategy")
        obj(self.source, "source")
        obj(self.reproduction, "reproduction")
        if self.cuts is not None:
            Plan.custom(len(self.data), array(self.cuts, "cuts"))
        if self.recording is not None:
            obj(self.recording, "recording")
            if self.cuts is None:
                raise ValueError("a recording requires its exact byte cuts")
        if self.expected is not None:
            self.expected = normalize(self.expected)

    @property
    def kind(self) -> str:
        return detect(self.data) if self.format == "auto" else self.format

    def plan(self, strategy: str | None = None) -> Plan:
        if strategy is None and self.cuts is not None:
            exact = Plan.custom(len(self.data), self.cuts)
            spec = self.reproduction.get("strategy")
            if isinstance(spec, str) and spec not in ("cuts", "full"):
                original = Plan.make(self.data, spec)
                if original.ends == exact.ends:
                    return original
            return exact
        return Plan.make(self.data, strategy if strategy is not None else self.strategy)

    def as_dict(self) -> Obj:
        value: Obj = {
            "schema": SCHEMA,
            "name": self.name,
            "format": self.format,
            "parser": self.parser,
            "strategy": self.strategy,
        }
        try:
            value["input"] = self.data.decode("utf-8")
        except UnicodeDecodeError:
            value["input_b64"] = base64.b64encode(self.data).decode("ascii")
        for key in ("expected", "cuts", "recording", "notes", "source", "reproduction"):
            v = getattr(self, key)
            if v is not None and v != "" and v != {}:
                value[key] = v
        return value

    @classmethod
    def from_dict(cls, value: Obj) -> Case:
        if obj(value, "case").get("schema") != SCHEMA:
            raise ValueError(f"expected schema {SCHEMA!r}")
        fields = {
            "name",
            "format",
            "parser",
            "strategy",
            "cuts",
            "notes",
            "source",
            "recording",
            "expected",
            "reproduction",
        }
        extra = set(value) - fields - {"schema", "input", "input_b64", "reproduction"}
        if extra:
            raise ValueError(f"unknown case fields: {sorted(extra)}")
        if ("input" in value) == ("input_b64" in value):
            raise ValueError("provide exactly one of input and input_b64")
        if "input_b64" in value:
            data = base64.b64decode(string(value["input_b64"], "input_b64"), validate=True)
        else:
            data = string(value["input"], "input").encode("utf-8")
        return cls(data, **{key: value[key] for key in fields.intersection(value)})

    @classmethod
    def read(cls, path: Path) -> Case:
        if path.stat().st_size > MAX_FILE:
            raise ValueError("case file exceeds 16 MiB")
        data = path.read_bytes()
        if path.name.endswith(".case.json"):
            return cls.from_dict(loads(data.decode("utf-8-sig")))
        return cls(data, path.name)
