# StreamCheck 0.2.0 validation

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
```

| Check | Observed result |
| --- | --- |
| Case library | 16/16 matched the expected diagnoses. Six had no findings and ten reproduced known faults. |
| SDK comparison | `RESOLVED`. The same input produced one call under Semantic Kernel 1.45.0 and two under 1.46.0. |
| Minimized reproduction | The diagnosis matched the saved signature and the generated unit test passed. |
| Four valid inputs across six strategies | 24/24 passed with a baseline. |

The `replay` command prints `FAIL` for the saved xLAM parser result and `Verified diagnoses: 1/1` for the regression check. Its exit code is zero because the expected failure was reproduced.

## Developer checks

| Check | Observed result |
| --- | --- |
| Python versions | 176 tests passed on each of 3.10.20, 3.11.15, 3.12.13, 3.13.13 and 3.14.6. |
| Line coverage | 93.91% for the `streamcheck` Python package. Browser assets and optional external adapters are outside this measurement. |
| Browser | Headless Chrome exercised import, playback, boundary reduction, version comparisons, numeric precision, report export and reopening from disk. The offline report made zero HTTP requests during replay. |
| Layout | The browser test checked the workspace at six widths from 360 to 1,440 pixels and the chunk strategy table at four widths from 320 to 1,440 pixels. |
| Workflow and static checks | actionlint 1.7.12, Ruff, mypy and the JavaScript syntax check passed. |
| Upstream code | All seven fresh parser and SDK recordings matched the saved output and diagnostic signatures. The 114-run xLAM experiment reproduced the bundled JSON byte for byte. |

These checks use saved text and constructed events. They cover parsing and aggregation, without running model inference or measuring GPU behavior, tokenizer output or live network conditions.

See the [development instructions](../README.md#development), [integration guide](../integrations/README.md) and [experimental results](experiments.md) to repeat the checks.
