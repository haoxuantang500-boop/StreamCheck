# StreamCheck 0.3.1 validation

These results were measured on macOS arm64 on December 20, 2026. The [GitHub Actions history](https://github.com/haoxuantang500-boop/StreamCheck/actions/workflows/tests.yml) has separate Ubuntu results and downloadable reports for each run.

## Verify the bundled cases

Run from the repository root with Python 3.10 or later. The commands in this section require only the standard library.

```bash
python3 -m streamcheck corpus --quiet
python3 -m streamcheck diff kernel-145 kernel-146
python3 -m streamcheck replay docs/repro/*.case.json
python3 -m unittest discover -s docs/repro
python3 -m streamcheck check --example chat-parallel --example claude-unicode \
  --example hermes-tags --example ollama-indexless --matrix --require-baseline --quiet
python3 -m streamcheck check --example sglang-weather --parser native \
  --require-baseline --sweep --quiet
```

| Check | Observed result |
| --- | --- |
| Case library | 18/18 matched the expected diagnoses. Six had no findings and twelve reproduced known faults. |
| SDK comparison | `RESOLVED`. The same input produced one call under Semantic Kernel 1.45.0 and two under 1.46.0. |
| Minimized reproduction | The diagnosis matched the saved signature and the generated unit test passed. |
| Four valid inputs across six strategies | 24/24 passed with a baseline. |
| UTF-8 reference scan | All 128 single splits and the one-chunk control matched the recorded batch result. |
| [Split argument value](experiments.md#trace-an-interleaved-field) | Three original byte ranges were identical across six strategies. The identical value in a second call was excluded. |
| [Dropped second call simulation](experiments.md#scan-every-single-split) | 54 of 120 split points passed. Only offsets 66–119 separated the two closing braces. |

The `replay` command prints `FAIL` for the saved xLAM parser result and `Verified diagnoses: 1/1` for the regression check. Its exit code is zero because the expected failure was reproduced.

## Developer checks

| Check | Observed result |
| --- | --- |
| Python versions | 242 tests passed on each of 3.10.20, 3.11.15, 3.12.13, 3.13.13 and 3.14.6. |
| Line coverage | 95.03% for the `streamcheck` Python package. Browser assets and optional external adapters are outside this measurement. |
| Browser | Headless Chrome exercised import, playback, boundary reduction, version comparisons, number precision, field tracing, scans and reopening exported reports from disk. A 78-fragment trace remained navigable across the 64th fragment. The offline report made zero HTTP requests during replay. |
| Demo labels | All 12 built-in failure cases retained their labels in HTML. The 6 passing cases and a reimported recording had no demo labels. The reimported recording still reported the missing Chicago call. |
| Layout | The demo badge and diagnosis were checked at 18 widths from 320 to 1,440 pixels, including a 653-pixel split view. The trace and split controls were also checked at 320 pixels. |
| Workflow and static checks | actionlint 1.7.12, Ruff, mypy and the JavaScript syntax check passed. |
| Upstream recordings | During 0.3.0 validation, all seven fresh parser and SDK recordings matched the saved output and diagnostic signatures. The 114-run xLAM experiment reproduced the bundled JSON byte for byte. Version 0.3.1 replays these same recordings. |

Each Python job uploads `tests.xml`, `corpus.xml`, `corpus.json`, `corpus.html`, `kernel.json`, `matrix.xml`, `splits.xml` and `splits.json`. For a failed split, use its JUnit label as a replay strategy, such as `-s cuts:65`. In the corpus artifacts, a successful verification means the diagnostic matched the expected outcome.

These checks use saved text and constructed events. They cover parsing and aggregation, without running model inference or measuring GPU behavior, tokenizer output or live network conditions.

See the [development instructions](../README.md#development), [integration guide](../integrations/README.md) and [experimental results](experiments.md) to repeat the checks.
