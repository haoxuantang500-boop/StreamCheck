"""CPU-only parser lab. No framework code is fetched during a replay.

Run 'python integrations/pinned.py fetch' ONCE to opt into downloading the
five pinned upstream source files. See integrations/README.md for limitations.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import os
import sys
import urllib.request
import uuid
from pathlib import Path
from types import ModuleType, SimpleNamespace

ROOT = Path(os.environ.get("STREAMCHECK_LAB", Path(__file__).with_name(".sources")))
SG = "937059aa24"
VL = "v0.34.0"
PIN = {
    f"{SG}/base_format_detector.py": "e5761b9e1bb04feda5f598935ccfa842b0564843fbfbb473ddb71aaa245dca75",
    f"{SG}/core_types.py": "fc902feb50ce338d9ed6c3571fd606bc0ea923c3329e9de9d36bb499f49326b8",
    f"{SG}/mistral_detector.py": "b345f1fe480b6134c54851a962bf5fd3140c863a1594bcd79c09eaa9870bceee",
    f"{SG}/utils.py": "96296d4372cb4514d7710dbc50812ddee86e586f0a9615e0becedcd723a1b2a3",
    f"{VL}/xlam_tool_parser.py": "43adf2bc03d7908ef79088aa1a1dae863453619a3b738f5b7173de5b7d8a2e02",
}


def verify(key, data):
    if hashlib.sha256(data).hexdigest() != PIN[key]:
        raise ValueError(f"SHA-256 mismatch for {key}")


def fetch():
    for key in PIN:
        version, name = key.split("/")
        path = ROOT / key
        if path.is_file():
            verify(key, path.read_bytes())
            print("Verified", key)
            continue
        url = (
            f"sgl-project/sglang/{SG}/python/sglang/srt/function_call/{name}"
            if version == SG
            else f"vllm-project/vllm/{VL}/vllm/tool_parsers/{name}"
        )
        with urllib.request.urlopen(
            "https://raw.githubusercontent.com/" + url, timeout=30
        ) as response:
            data = response.read(1024 * 1024)
        verify(key, data)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print("Saved", key)


def load(module, key):
    path = ROOT / key
    source = path.read_bytes()
    verify(key, source)
    spec = importlib.util.spec_from_file_location(module, path)
    target = importlib.util.module_from_spec(spec)
    sys.modules[module] = target
    # Run the exact bytes just checked, without importing upstream package initializers.
    exec(compile(source, str(path), "exec", dont_inherit=True), target.__dict__)
    return target


def shim(name, **members):
    mod = ModuleType(name)
    vars(mod).update(members)
    sys.modules[name] = mod


def mistral(req):
    shim("sglang.srt.entrypoints.openai.protocol", Tool=SimpleNamespace, ToolChoice=str)
    shim(
        "sglang.srt.environ",
        envs=SimpleNamespace(SGLANG_FORWARD_UNKNOWN_TOOLS=SimpleNamespace(get=lambda: False)),
    )
    for name in ("core_types", "utils", "base_format_detector", "mistral_detector"):
        mod = load(f"sglang.srt.function_call.{name}", f"{SG}/{name}.py")
    detector = mod.MistralDetector
    tools = [
        SimpleNamespace(function=SimpleNamespace(name=n, parameters={"type": "object"}))
        for n in req["tools"]
    ]
    batch = detector().detect_and_parse(req["text"], tools)
    stream = detector()
    deltas = []
    for number, chunk in enumerate(req["chunks"], 1):
        if not chunk:
            continue
        for segment in stream.parse_streaming_segments(chunk, tools):
            for call in segment.calls:
                deltas.append(
                    {
                        "chunk": number,
                        "index": call.tool_index,
                        "name": call.name or "",
                        "arguments": call.parameters,
                    }
                )
    return {
        "engine": "SGLang · MistralDetector",
        "version": SG,
        "batch": [{"name": c.name, "arguments": c.parameters} for c in batch.calls],
        "deltas": deltas,
    }


class Record(SimpleNamespace):
    def model_dump(self, exclude_none=False):
        return {k: v for k, v in vars(self).items() if not exclude_none or v is not None}


class ParserBase:
    def __init__(self, tokenizer, tools=None):
        self.model_tokenizer = tokenizer
        self.tools = tools


def xlam(req):
    shim("vllm.entrypoints.openai.chat_completion.protocol", ChatCompletionRequest=Record)
    shim("vllm.renderers.chat_utils", make_tool_call_id=lambda: "call_" + uuid.uuid4().hex)
    shim(
        "vllm.entrypoints.generate.base.protocol",
        DeltaFunctionCall=Record,
        DeltaMessage=Record,
        DeltaToolCall=Record,
        ExtractedToolCallInformation=Record,
        FunctionCall=Record,
        ToolCall=Record,
    )
    shim("vllm.tool_parsers.abstract_tool_parser", Tool=Record, ToolParser=ParserBase)
    shim("vllm.logger", init_logger=logging.getLogger)
    shim("vllm.tokenizers", TokenizerLike=object)
    shim("vllm.utils", random_uuid=lambda: uuid.uuid4().hex)
    parser = load("xlam_tool_parser", f"{VL}/xlam_tool_parser.py").xLAMToolParser
    request = Record()
    batch = parser(None).extract_tool_calls(req["text"], request)
    stream = parser(None)
    previous = ""
    deltas = []
    for number, chunk in enumerate(req["chunks"], 1):
        if not chunk:
            continue
        current = previous + chunk
        out = stream.extract_tool_calls_streaming(previous, current, chunk, [], [], [], request)
        previous = current
        for call in getattr(out, "tool_calls", None) or []:
            fn = call.function
            if not isinstance(fn, dict):
                fn = fn.model_dump(exclude_none=True)
            deltas.append({"chunk": number, "index": call.index, **fn})
    return {
        "engine": "vLLM · xLAMToolParser",
        "version": VL,
        "batch": [c.function.model_dump() for c in batch.tool_calls],
        "deltas": deltas,
    }


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    else:
        req = json.load(sys.stdin)
        run = {"json": xlam, "mistral": mistral}.get(req["format"])
        if not run:
            sys.exit("pinned.py expects json (xLAM) or mistral format")
        json.dump(run(req), sys.stdout, ensure_ascii=True)
