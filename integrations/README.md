# Run upstream parsers and SDKs

The bundled recordings work offline with `python3 -m streamcheck ui --open`. Use the optional environments below to capture fresh outputs or test new chunk boundaries against upstream code. Run the commands from the repository root. The examples use uv and Python 3.12.

## SGLang and vLLM in isolation

```bash
uv venv --python 3.12 .venv-lab
uv pip install --python .venv-lab/bin/python -r integrations/requirements.txt
.venv-lab/bin/python integrations/pinned.py fetch
python3 -m integrations.verify_recordings --pinned .venv-lab/bin/python
```

`fetch` downloads only the [pinned SGLang modules](https://github.com/sgl-project/sglang/tree/937059aa24/python/sglang/srt/function_call) and [vLLM v0.34.0 xLAM parser](https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/tool_parsers/xlam_tool_parser.py). The adapter checks pinned SHA-256 digests on download and before execution. Sources are stored in `integrations/.sources` by default. Set `STREAMCHECK_LAB` to use a different directory. The upstream projects retain their licenses.

- **SGLang** uses the original `core_types.py`, `utils.py`, `base_format_detector.py` and `mistral_detector.py`. Lightweight objects supply tool declarations and environment flags. Separate instances run `detect_and_parse` on the full input and `parse_streaming_segments` on successive chunks.
- **vLLM** uses the original `xlam_tool_parser.py`. Lightweight objects stand in for requests, base initialization and output containers. The parser's text handling and state transitions run directly. Token ID arguments are empty lists. Randomly generated tool call IDs are omitted from the recording.
- Both paths bypass model inference, GPU drivers, tokenizers, schedulers and network services. To test the complete serving path, capture an SSE response and supply an independent baseline. Results apply to the tested inputs and versions.

### Minimize a real failure

The first command should exit with status 1 and write the minimized recording and regression test. The next two commands work offline.

```bash
python3 -m streamcheck check --example vllm-truncated \
  --adapter integrations/pinned.py --adapter-python .venv-lab/bin/python \
  --minimize --repro artifacts/xlam
python3 -m streamcheck replay artifacts/xlam/*.case.json
python3 -m unittest discover -s artifacts/xlam
```

### Scan all byte splits with the pinned parser

```bash
python3 -m streamcheck check --example vllm-truncated \
  --adapter integrations/pinned.py --adapter-python .venv-lab/bin/python \
  --sweep --json artifacts/xlam-splits.json --html artifacts/xlam-splits.html
```

The adapter starts a fresh parser for the whole input and for each of the 56 interior byte offsets. This example exits with code 1. The control and splits 1–22 yield `MISSING_ARGUMENTS`. Splits 23–56 yield `INVALID_ARGUMENTS`. Open the saved HTML, select **Split scan** and switch between 22 and 23 to see the extra opening brace. For a custom adapter, keep the engine name and version constant across the scan.

### Repeat the 114-run experiment

Each trial loads the parser in a fresh process and records the output and boundary fingerprint. A successful `cmp` produces no output.

```bash
python3 -m integrations.sweep --pinned .venv-lab/bin/python --output artifacts/xlam-experiment.json
cmp artifacts/xlam-experiment.json streamcheck/examples/xlam-experiment.json
```

See the [results and limitations](../docs/experiments.md) for the full breakdown.

## Compare two Semantic Kernel releases

Install each release in a separate environment. The explicit Azure prerelease dependency satisfies package metadata for these versions. The experiment makes no Azure requests. These SDK installs are substantially larger than the isolated parser dependencies.

```bash
for v in 1.45.0 1.46.0; do
  uv venv --python 3.12 ".venv-sk-$v"
  uv pip install --python ".venv-sk-$v/bin/python" \
    "semantic-kernel[ollama]==$v" "ollama==0.6.5" "azure-ai-agents==1.2.0b6"
done

python3 -m integrations.verify_recordings \
  --kernel-145 .venv-sk-1.45.0/bin/python \
  --kernel-146 .venv-sk-1.46.0/bin/python
```

[semantic.py](semantic.py) supplies known Ollama messages to the installed SDK's streaming and non-streaming interfaces. It combines streaming messages using the SDK's addition operator. Only the return value of `ollama.AsyncClient.chat` is stubbed. No Ollama server or model download is needed. The adapter uses internal methods specific to the tested versions.

## Connect another parser

Set `--adapter` to a trusted local Python script and `--adapter-python` to its environment's interpreter. StreamCheck starts one process per partition without shell expansion. The adapter reads one JSON object from stdin and writes one JSON object to stdout. Send logs to stderr.

The timeout defaults to 20 seconds per invocation. Override it with `--timeout`. A nonzero exit code, timeout or invalid output is a run error. Review the script before running it. It has your local account's permissions. Neither a browser request nor a case file can specify an adapter command.

### Request

| Field | Value |
| --- | --- |
| `protocol` | Integer `1` |
| `format` | Resolved input format |
| `text` | Complete input as UTF-8 text |
| `chunks` | Incrementally decoded strings at the requested byte boundaries. An incomplete multibyte sequence can yield an empty string. |
| `ends` | Cumulative byte counts at the end of each chunk, including EOF |
| `tools` | Function names from the explicit baseline or native batch parser. With custom syntax, use `--expect` to supply tool names. |

### Response

In this example the first chunk emits a name and the second emits the arguments. Run the framework's batch and streaming paths independently to generate the two outputs.

```json
{
  "engine": "example-parser",
  "version": "1.0",
  "batch": [{"name": "echo", "arguments": {"text": "ok"}}],
  "deltas": [
    {"chunk": 1, "index": 0, "name": "echo"},
    {"chunk": 2, "index": 0, "arguments": "{\"text\":\"ok\"}"}
  ]
}
```

- `chunk` uses nondecreasing, one-based chunk numbers. Multiple deltas can share a chunk. If an aggregate is visible only at EOF, use the last chunk and document this in the case notes.
- `index` is the zero-based call position. `choice` defaults to 0 and `id` is optional. Arguments can be JSON fragments or complete objects. Deltas are assembled in arrival order.
- StreamCheck adds a fingerprint of the input and boundaries. Use `replay` without the framework installed. Changing the partition requires rerunning the adapter.
- `--expect` takes precedence over the adapter's batch output. Omit it to compare the framework's two parsing paths. Run a separate check with a verified baseline if both paths could be wrong.

```bash
python3 -m streamcheck check output.txt --format json \
  --adapter ./my_parser.py --adapter-python .venv-parser/bin/python \
  -s chars:4 --record artifacts/current.case.json
python3 -m streamcheck diff artifacts/before.case.json artifacts/current.case.json
```
