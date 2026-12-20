# StreamCheck

[![StreamCheck tests](https://github.com/haoxuantang500-boop/StreamCheck/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/haoxuantang500-boop/StreamCheck/actions/workflows/tests.yml)

**Replay streaming LLM tool calls offline. Find missing calls, truncated arguments and the chunk boundaries that trigger them.**

A model emits two weather calls, one for London and one for Chicago. The client receives only London. StreamCheck lets you step through the bytes, compare each call with the non-streaming result and save a failing case as a regression test.

[Download the offline demo](https://github.com/haoxuantang500-boop/StreamCheck/releases/download/v0.2.0/StreamCheck-report.html) · [Explore the experiments](docs/experiments.md) · [Connect a parser](integrations/README.md)

![StreamCheck highlighting the missing Chicago weather call at the end of a 25-chunk SGLang recording](docs/overview.png)

## Quick start

Open the downloaded HTML file in a browser to explore the recorded cases. To import your own data or change how the input is split, run the local app with **Python 3.10+**. The core uses only the standard library. You can work offline without a GPU, model weights or API keys.

```bash
git clone https://github.com/haoxuantang500-boop/StreamCheck.git
cd StreamCheck
python3 -m streamcheck ui --open
```

On macOS, you can also double-click **Launch StreamCheck.command** in the extracted project. The server listens on a free loopback port. Press `Ctrl+C` to stop it. Export imported cases before refreshing the page.

### Trace a missing call

1. Open **Parallel weather calls**. Select **Show in source** to highlight the Chicago object. Its last byte arrives in chunk 24. The stream ends in chunk 25 without a matching call.
2. Use the arrow keys to step through chunks or press Space to play and pause. **Events** shows which updates the parser emitted.
3. Open **Truncated arguments** and select **Chunk experiment**. Compare widths 16 and 1 on the same 57-byte input. Then choose **Single splits** and select 48 to replay a two-chunk failure.
4. Open **Merged calls · 1.45** and select **Compare runs** to inspect the same input under two Semantic Kernel releases.

## Check a capture

Use **Import** to paste or drop raw model output, an SSE body, NDJSON or a `.case.json` file. Supply an independent non-streaming response when available. **Export** saves the case, JSON diagnostics or a self-contained HTML report.

The CLI accepts files, `-` for standard input and directories of `*.case.json` files. Try it first with the bundled cases.

```bash
python3 -m streamcheck examples
python3 -m streamcheck check --example chat-parallel --matrix
python3 -m streamcheck check --example sglang-parallel --repro artifacts/repros
```

The third command exits with code **1**. The SGLang recording contains a missing call. The following commands verify that the saved diagnosis is reproducible.

```bash
python3 -m streamcheck replay artifacts/repros/*.case.json
python3 -m unittest discover -s artifacts/repros
```

For a real capture, save the decoded response body as `response.sse` and the expected calls or non-streaming response as `nonstream.json`.

```bash
python3 -m streamcheck check response.sse --expect nonstream.json \
  --matrix --require-baseline --ignore-ids \
  --json artifacts/report.json --html artifacts/report.html \
  --junit artifacts/results.xml --repro artifacts/repros
```

Use `--ignore-ids` when separate requests assign fresh call IDs. Conflicting IDs within one stream still produce findings. Check that the requests should produce the same calls, since sampling can change the result.

| Command | What it checks |
| --- | --- |
| `ui --open` | Start the local browser app. |
| `examples --export DIR` | Copy the bundled cases without overwriting existing files. |
| `check` | Fail if any run has findings. |
| `replay` | Verify the saved input digest and diagnostic signature. |
| `corpus` | Verify that every bundled case matches its expected diagnostic codes, including known failures. |
| `diff A B` | Compare two saved cases or example IDs. Succeed if the runs are comparable and B passes. |

Check commands return **0** for success, **1** for findings or changed diagnoses and **2** for input, configuration or adapter errors. Use `--json -` for machine-readable output. After installing the wheel, use `streamcheck` in place of `python3 -m streamcheck`.

## Vary the chunk boundaries

| Option | Input delivered per callback |
| --- | --- |
| `-s full` | All bytes in one streaming callback, compared with the non-streaming path |
| `-s char` or `-s chars:8` | One or eight Unicode code points |
| `-s bytes:1` | One byte, including splits inside UTF-8 characters |
| `-s random:17:42` | One to 17 bytes, using seed 42 |
| `-s cuts:10,24` | Split after bytes 10 and 24 |
| `--matrix` | Full input, widths of 1, 2 and 8 characters, single bytes and seeded random chunks |
| `--sweep` | Full input and every possible single split, up to 1,024 bytes |
| `--repro DIR --minimize` | Remove unnecessary splits while preserving the input and diagnostic signature |

Repeat `-s` to try several strategies. A recording preserves its original boundaries. To use new boundaries, choose `--parser native` for the reference implementation or supply a [trusted adapter](integrations/README.md) to run upstream parser code again. Character counts and token counts can differ.

## Recorded results

| Implementation | Controlled input | Observed result |
| --- | --- | --- |
| [SGLang MistralDetector](https://github.com/sgl-project/sglang/issues/57813) · `937059aa24` | London and Chicago, five characters per chunk | The batch parser returned two calls. The stream emitted one. |
| [vLLM xLAMToolParser](https://github.com/vllm-project/vllm/issues/73621) · `v0.34.0` | One 57-byte input, 114 runs | 48 of 57 fixed widths failed. Width 16 returned just `{` for the arguments. Width 1 passed. |
| [Semantic Kernel Ollama](https://github.com/microsoft/semantic-kernel/issues/14614) · `1.45.0` and `1.46.0` | Two calls from the same 22-chunk NDJSON capture | Version 1.45.0 merged their arguments. Version 1.46.0 kept the calls separate. |

The SGLang and vLLM runs use upstream parser code in isolation. The SDK comparison uses installed releases with a stubbed Ollama network response. The library labels synthetic fixtures and fault simulations separately. These [measurements](docs/experiments.md) apply to the specified inputs and versions.

```bash
python3 -m streamcheck diff kernel-145 kernel-146 --html artifacts/versions.html
python3 -m streamcheck diff vllm-truncated vllm-character --allow-rechunk
python3 -m streamcheck corpus --html artifacts/streamcheck.html
```

## What a capture can prove

- With only a client stream, `wire-replay` checks that changing transport boundaries preserves the result. Detecting a call omitted upstream requires additional evidence such as a baseline, raw output or a completion snapshot. Use `--require-baseline` in strict CI.
- Completion snapshots are checked separately. A valid snapshot cannot hide broken deltas. A missing-call marker shows when the loss became observable. Locating the server-side cause may require server logs.
- Redact inputs and exports before sharing them. StreamCheck never executes the requested tools. External adapters run with your local account's permissions.
- The [format reference](docs/format.md) lists supported function calls. Live capture, inference, tokenization and provider-specific server tools are outside the current scope.

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q --cov=streamcheck --cov-fail-under=90
ruff check streamcheck tests integrations
ruff format --check streamcheck tests integrations
mypy streamcheck
```

Run the browser checks separately. Set `STREAMCHECK_BROWSER=chrome` to use an installed Chrome instead of downloading Chromium.

```bash
python -m pip install playwright
python -m playwright install chromium
python -m tests.ui_smoke
```

[GitHub Actions](.github/workflows/tests.yml) runs on pushes, pull requests and manual dispatches. It tests Python 3.10–3.14, builds the distribution, checks the browser app and uploads JUnit XML, JSON and the offline report.

[Formats and API](docs/format.md) · [Experiments](docs/experiments.md) · [Integrations](integrations/README.md) · [Architecture](docs/architecture.md) · [Validation](docs/validation.md)
