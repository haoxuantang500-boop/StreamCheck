# Reproducing streaming tool call failures

The recordings in this repository capture parser behavior on specific inputs and versions. Each trial starts with fresh parser state. These counts describe the experiment and cannot estimate how often a failure occurs in production.

| Question | Replay |
| --- | --- |
| Did the second call reach the stream? | `python3 -m streamcheck check --example sglang-parallel` |
| Does the same text parse differently at another width? | `python3 -m streamcheck diff vllm-truncated vllm-character --allow-rechunk` |
| Does an SDK upgrade change aggregation? | `python3 -m streamcheck diff kernel-145 kernel-146` |

The first command exits with status 1 because it detects the missing call. To rerun the upstream code, see the [integration guide](../integrations/README.md).

## SGLang drops the second parallel call

[SGLang issue #57813](https://github.com/sgl-project/sglang/issues/57813) describes a missing call in a Mistral array. The experiment pins the [Mistral detector](https://github.com/sgl-project/sglang/blob/937059aa24/python/sglang/srt/function_call/mistral_detector.py) and its [base class](https://github.com/sgl-project/sglang/blob/937059aa24/python/sglang/srt/function_call/base_format_detector.py) to `937059aa24`. One instance runs `detect_and_parse` on the full input. A separate instance receives each chunk via `parse_streaming_segments`. The adapter stops at the final input byte without adding an empty callback.

The [London and Chicago case](../streamcheck/examples/sglang-parallel.case.json) contains 121 ASCII bytes. The detector receives five characters per chunk. The last chunk contains only `]`.

| Chunk | Input or output observed at this point |
| --- | --- |
| 7 | The stream emits the first name, `get_weather`. |
| 13–14 | Two argument fragments combine to form `{"city": "London"}`. |
| 24 | The Chicago object closes. Its byte range is `[67, 120)`. The stream has emitted no second call. |
| 25 | The array ends. The batch parser returned two calls. The stream produced only London. |

The tool marks **chunk 24** as the source location and **chunk 25** as the first point where the missing call is certain. A parser could still have flushed pending output in the last callback. These observations isolate the discrepancy to the parser paths but cannot identify a specific server-side line.

The [UTF-8 city names case](../streamcheck/examples/sglang-weather.case.json) uses Beijing and Shanghai written in Chinese. It has the same 121 code points and 25 chunks, but 129 bytes. The second object's byte range moves to `[72, 128)`. A third recording, [Weather and math](../streamcheck/examples/sglang-mixed.case.json), loses the second call even when the streaming parser receives the entire string in one callback.

## vLLM xLAM depends on where the text is split

[vLLM issue #73621](https://github.com/vllm-project/vllm/issues/73621) reports truncation with multi-token chunks. This experiment feeds **text** to the [v0.34.0 xLAM parser](https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/tool_parsers/xlam_tool_parser.py) in isolation. It bypasses the tokenizer and serving layer. The widths below count characters and cannot be mapped directly to token counts.

All 114 runs use these exact 57 ASCII bytes, including spaces and excluding a trailing newline.

```json
[{"name": "get_weather", "arguments": {"city": "Paris"}}]
```

The SHA-256 digest is `cbe771ad7119bcfbc70a03a9cd964bc0465c6b0bffd1a776a8351be15d133f88`. The [recordings](../streamcheck/examples/xlam-experiment.json) preserve the batch call, streaming deltas, version and boundary fingerprint for each run.

![The xLAM experiment grid with 9 passing and 48 failing fixed widths](experiment.png)

| Partition | Runs | Passed | Invalid argument JSON | No arguments emitted |
| --- | ---: | ---: | ---: | ---: |
| Fixed widths of 1 to 57 characters | 57 | 9 | 47 | 1 |
| One split after byte 1 through 56 | 56 | 0 | 34 | 22 |
| Whole input in a single callback | 1 | 0 | 0 | 1 |

Widths **1, 2, 4, 5, 7, 8, 11, 14 and 28** passed. Width 3 failed and width 4 passed, so a simple size threshold cannot explain the outcome. Width 57 and the whole-input control are separate runs with the same boundaries.

For splits after bytes 1–22, the stream emitted just the tool name. For splits after bytes 23–56, it also emitted an opening brace. This is consistent with the parser returning the name, opening brace and remaining arguments in separate steps.

### Reduce four chunks to two

Start with `chars:16` and interior offsets 16, 32 and 48. The minimizer removes boundaries, reruns the parser and retains a change only if it preserves the diagnostic signature. After three trials it keeps just the split at byte 48. All 57 input bytes are unchanged.

| Byte range | Input | Emitted delta |
| --- | --- | --- |
| `[0, 48)` | `[{"name": "get_weather", "arguments": {"city": "` | `get_weather` |
| `[48, 57)` | `Paris"}}]` | `{` |

One chunk yields `MISSING_ARGUMENTS`. Two chunks are therefore the smallest partition that can reproduce `INVALID_ARGUMENTS` for this input. The general minimizer has a trial budget and cannot guarantee a global minimum for arbitrary cases.

Run the [saved case](repro/truncated_arguments_acf948592760.case.json) and its [generated regression test](repro/test_truncated_arguments_acf948592760.py) without upstream dependencies.

```bash
python3 -m streamcheck replay docs/repro/*.case.json
python3 -m unittest discover -s docs/repro
```

## Semantic Kernel merges two indexless Ollama calls

[Semantic Kernel issue #14614](https://github.com/microsoft/semantic-kernel/issues/14614) describes aggregation when call indices are absent. The test constructs a 386-byte Ollama NDJSON stream containing a Paris weather query and a Tokyo time query. Each SDK release runs in its own Python 3.12 environment with `ollama==0.6.5`. The only stub replaces the response from `ollama.AsyncClient.chat`.

The non-streaming path receives both tools in one message. The streaming path receives them in separate events, then combines the messages using the SDK's addition operator.

| SDK release | Non-streaming calls | Aggregated stream |
| --- | ---: | --- |
| [1.45.0](../streamcheck/examples/kernel-145.case.json) | 2 | One `get_weather` call with both `city` and `zone` |
| [1.46.0](../streamcheck/examples/kernel-146.case.json) | 2 | Separate `get_weather` and `get_time` calls with the correct arguments |

`python3 -m streamcheck diff kernel-145 kernel-146` reports `RESOLVED`. Both runs use identical 18-byte chunks and the same JSON events. StreamCheck reconstructs NDJSON before handing complete event objects to the SDK. The aggregate is observable only after combining all messages, so the recording places it at the end of the stream.

Compare the Ollama connector in [1.45.0](https://github.com/microsoft/semantic-kernel/blob/python-1.45.0/python/semantic_kernel/connectors/ai/ollama/services/ollama_chat_completion.py) and [1.46.0](https://github.com/microsoft/semantic-kernel/blob/python-1.46.0/python/semantic_kernel/connectors/ai/ollama/services/ollama_chat_completion.py).

## Synthetic cases and controls

[Argument type drift](../streamcheck/examples/chat-drift.case.json) uses synthetic deltas inspired by [SGLang issue #35564](https://github.com/sgl-project/sglang/issues/35564). It checks integer, string and Boolean differences. The eight parsers mentioned in that issue were outside this experiment. The two cases labeled `simulation` deliberately inject faults so you can change the chunk boundaries and watch their effects.

Run `python3 -m streamcheck corpus --quiet` to verify all 18 primary cases. With the development dependencies installed, `python -m pytest tests/test_compare.py` also checks every recorded xLAM trial.

### Trace an interleaved field

The [Split argument value fixture](../streamcheck/examples/chat-split-value.case.json) has two `get_stock` calls. The first should request `KB-104` and the second `KB-140`. Both calls emit `KB-140`, split across a different set of deltas. A text search cannot identify the faulty call.

```bash
python3 -m streamcheck check --example chat-split-value --json artifacts/trace.json
```

This check exits with code 1. Inspect `/items/0/sku` on call #0. The reported ranges `[128, 133)`, `[364, 366)` and `[464, 467)` include the escaped quotes in the original SSE body. At 19 bytes per chunk they fall in chunks 7, 20 and 25. The event becomes available at chunk 26. Changing the chunk width changes the chunk numbers while preserving all three byte ranges.

### Scan every single split

The [Dropped second call simulation](../streamcheck/examples/single-callback.case.json) accepts only the first object that closes during each callback. It uses the same 121 London and Chicago bytes as the SGLang case. The behavior here comes from the simulated rule.

```bash
python3 -m streamcheck check --example single-callback --sweep \
  --html artifacts/splits.html --json artifacts/splits.json
```

The first object closes after byte 66 and the second after byte 120. Select **Split scan** in the saved report to replay any offset.

| Split after byte | Splits | Result | Why |
| --- | ---: | --- | --- |
| 1–65 | 65 | Missing call | Both objects close in the second chunk. |
| 66–119 | 54 | Passed | One object closes in each chunk. |
| 120 | 1 | Missing call | Both objects close in the first chunk. |

The one-chunk control fails as well, giving 67 failures in 121 runs. The scan groups neighboring offsets by diagnostic signature. A split can change the type of failure without fixing it, as in the [xLAM experiment](#vllm-xlam-depends-on-where-the-text-is-split).

![The byte split scan showing a passing interval between offsets 66 and 119](sweep.png)

For a passing control, reparse the Chinese city names with the reference parser and the saved batch baseline.

```bash
python3 -m streamcheck check --example sglang-weather --parser native \
  --require-baseline --sweep --quiet
```

All 128 interior splits and the one-chunk control pass, including cuts inside multibyte characters. This checks the reference parser. [Rerun the adapter](../integrations/README.md) to measure an upstream implementation on new partitions.
