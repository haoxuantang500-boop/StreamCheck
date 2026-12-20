# Inputs, cases and diagnostics

## Choose the input layer

Each check represents one model response. For an HTTP capture, remove the headers and decode transfer encoding and compression. Supply the resulting SSE or NDJSON body. Preserve line endings, escapes, JSON whitespace and the last delimiter. Each affects the byte offsets.

| `--format` | Accepted input | Framing |
| --- | --- | --- |
| `json` | A call object, an array of calls or a supported non-streaming API response | One JSON root followed by optional whitespace |
| `mistral` | Optional prose followed by `[TOOL_CALLS] [{…}, {…}]` | Each call is located at its closing brace |
| `hermes` | One or more `<tool_call>…</tool_call>` blocks containing an object or array | Prose may appear between tags. Tags inside strings are literal text. |
| `sse` | OpenAI Chat, OpenAI Responses or Claude Messages events | Blank lines dispatch events. Multiline data, comments, BOM, CR, LF and CRLF are supported. |
| `ndjson` | One event per line, including Ollama and line-delimited versions of the events above | The last line may omit the newline |
| `auto` | Default inference from the initial fields, markers or first JSON line | Set the format explicitly for ambiguous input. |

The reference parser accepts JSON argument objects, JSON-encoded argument strings and `function` wrappers. Use an [adapter](../integrations/README.md) for specialized syntax such as Mistral's compact `[ARGS]` notation, Gemma-specific markers or custom template languages.

### Protocol rules

- **OpenAI Chat.** Combine fragments by `choices[].index` and `tool_calls[].index`. Names and arguments accumulate separately. Calls can interleave and begin out of order. A missing modern call index or a gap in the final sequence produces a finding. Legacy `function_call` uses slot 0. SSE requires `[DONE]`. Line-delimited JSON also accepts a `finish_reason` on every choice.
- **OpenAI Responses.** Track functions by `output_index` and cross-check `item_id`. Validate the snapshots in `arguments.done`, `output_item.done` and `response.completed` independently. Preserve the raw argument deltas even when a final snapshot is valid.
- **Claude Messages.** Follow `content_block_start`, `input_json_delta.partial_json`, `content_block_stop` and `message_stop`. Keep the original block indices, including gaps occupied by text blocks. An initial empty object counts as `{}` if the block closes normally without argument deltas.
- **Ollama.** Each tool entry represents a complete call. When an index is absent, assign a new one in arrival order. Require `done: true`. Each input must use a single response and protocol.

The supported subset covers function tools in one response. Provider-hosted search, code execution, other non-function tools and multi-turn conversations are outside the current scope. Unknown events may be rejected. Recognized events unrelated to tools may be skipped.

Protocol references include [SSE framing](https://html.spec.whatwg.org/multipage/server-sent-events.html#parsing-an-event-stream), [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling), [Claude streaming](https://platform.claude.com/docs/en/build-with-claude/streaming) and [Ollama Chat](https://docs.ollama.com/api/chat).

## Save a reproducible case

The CLI treats files ending in `.case.json` as cases and other files as raw bytes. Save the following as `weather.case.json` and run `python3 -m streamcheck check weather.case.json`.

```json
{
  "schema": "streamcheck/1",
  "name": "Two weather calls",
  "format": "mistral",
  "input": "[TOOL_CALLS] [{\"name\":\"weather\",\"arguments\":{\"city\":\"London\"}},{\"name\":\"weather\",\"arguments\":{\"city\":\"Chicago\"}}]",
  "strategy": "bytes:3",
  "parser": "native",
  "expected": [
    {"name": "weather", "arguments": {"city": "London"}},
    {"name": "weather", "arguments": {"city": "Chicago"}}
  ]
}
```

The [JSON Schema](../streamcheck/case.schema.json) supports editor validation. The runtime also checks byte limits, cut ordering, argument JSON and recording fingerprints.

| Field | Meaning |
| --- | --- |
| `input` or `input_b64` | Supply exactly one. Use Base64 to preserve malformed UTF-8 bytes. |
| `expected` | Optional normalized call array, single call or supported non-streaming API response. An explicit `[]` means no calls are expected. |
| `choice`, `index` | Nonnegative integers. Canonical arrays default to choice 0 and the array position. Set both explicitly for multiple choices or interleaved text blocks, or supply the full API response. |
| `id` | Optional. Compared by default when provided. Use `--ignore-ids` for independently assigned request IDs. |
| `cuts` | Increasing interior byte offsets. Exclude 0 and the input length. An empty list delivers one chunk. This field overrides `strategy`. |
| `parser` | `native` selects the reference implementation. The `single` simulation keeps only the first object closed in a chunk. The `merge` simulation folds later Ollama calls into the first. |
| `recording` | Engine, version, batch output, deltas and a fingerprint of the bytes and boundaries. Cases cannot choose executable scripts. |
| `reproduction` | Engine, version, original strategy, input digest, comparison options and signature for `replay`. The `check` command keeps its own strict defaults. |
| `source`, `notes` | Provenance, case notes and optional upstream issue link. |

Use `check --record run.case.json` to save a single run, including a pass. Use `--repro DIR` to save only failures and generate Python `unittest` files. Both preserve the cuts. For regular partitions above 100,000 chunks without external adapters, the original strategy reconstructs the cuts without a large integer array. Digests help detect accidental changes. They do not authenticate the source.

## Python API

```python
from pathlib import Path

from streamcheck import Case, analyze, minimize
from streamcheck.reports import export_repro

raw = b'[{"name":"a","arguments":{}},{"name":"b","arguments":{}}]'
case = Case(raw, name="two calls", parser="single")
result = analyze(case, "full")
assert result.signature == (("MISSING_CALL", 0, 1, None),)

best, attempts = minimize(result)
path = export_repro(best, Path("artifacts"))
assert analyze(Case.read(path)).signature == result.signature
assert analyze(case, "char").ok
```

Each `analyze(case, strategy, adapter=..., trace=True)` call starts with clean state and returns a `Result`. Use `result.report(bounds=True)` for JSON-compatible diagnostics with chunk boundaries and `result.reproduction()` for a serializable case. StreamCheck never invokes the functions named in the input.

## Read a report

- **Positions.** `chunk` is one-based. `choice` and `index` are zero-based. Byte ranges are half-open, `[start, end)`. The `end` field counts bytes read. For encoding errors, `offset` is a zero-based byte offset. For argument JSON errors it is a zero-based character offset within the argument string.
- **Source.** `source_chunk` locates the closing input object or observed call. When available, `source_start` and `source_end` identify the original range. If a provider wraps several calls together, the range can cover the whole envelope.
- **Evidence.** `evidence=eof` means a missing call became certain only at end of stream. `discard` identifies an observable drop in a simulation. Argument differences point to the last related delta. Server logs may be needed to identify the upstream cause.
- **Baseline.** `oracle` can be `explicit`, `batch`, `adapter-batch`, `final-output`, `wire-replay` or `none`. A final snapshot belongs to the same response. Use an independent or manually verified baseline to check the snapshot itself. A wire-only replay tests consistency under different chunking.
- **Signature.** Each finding contributes a tuple of code, choice, index and argument path. The minimizer preserves the ordered signature while allowing chunk numbers to change. `diff` counts added and removed tuples. Inspect the reports for value changes within an unchanged signature.

| Stage | Common codes | Inspect first |
| --- | --- | --- |
| Decoding and input | `INVALID_UTF8`, `INVALID_INPUT`, `INCOMPLETE_INPUT` | Raw bytes, escapes and closing tags |
| Framing and protocol | `INVALID_FRAME`, `INCOMPLETE_FRAME`, `MISSING_TERMINATOR`, `EARLY_FINISH` | Blank lines, termination events and generation limits |
| Assembly | `MISSING_INDEX`, `INDEX_GAP`, `ID_REUSED`, `ID_CONFLICT` | Choice, call index and ID lifecycle |
| Arguments | `MISSING_ARGUMENTS`, `INVALID_ARGUMENTS`, `SNAPSHOT_MISMATCH` | Last argument delta and independent completion snapshots |
| Calls | `MISSING_CALL`, `EXTRA_CALL`, `NAME_MISMATCH`, `POSSIBLE_MERGE` | Counts, names and whether extra fields belong to a missing call |
| Fields | `ARGUMENT_TYPE`, `ARGUMENT_VALUE`, `MISSING_ARGUMENT`, `EXTRA_ARGUMENT` | JSON Pointer path. `~0` denotes a tilde and `~1` denotes a slash. |

`POSSIBLE_MERGE` requires the extra fields to match exactly one missing call's arguments and the original fields to remain unchanged. Treat this as a lead. The event stream alone cannot establish how an implementation merged its state.

Arguments must be JSON objects. Comparison ignores object key order and preserves array order and differences between integers, floats, Booleans and strings. Duplicate keys, non-finite numbers, lone surrogates and excessive nesting are rejected. Python uses double precision for floats. In supported browsers, `JSON.rawJSON` preserves large integers and forms such as `1.0` during display and export. Use the CLI for precision-sensitive exports on older browsers.

## Resource limits

| Resource | Limit |
| --- | ---: |
| Raw input in the CLI | 2 MiB |
| Raw input in the browser | 512 KiB |
| Case file | 16 MiB |
| Calls per run | 4,096 |
| Events in the timeline | 4,096 |
| Detailed findings | 120 |
| Input for an exhaustive single-split sweep | 1,024 bytes |
| Chunks per external adapter run | 100,000 |
| Input for browser minimization | 64 KiB |

Long events show a preview. Use **Raw input** to inspect the complete capture. Playback speed controls the inspection pace and carries no information about network latency.
