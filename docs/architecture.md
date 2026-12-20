# Architecture and test strategy

StreamCheck answers two questions independently. What calls should this input produce? What did the streaming parser emit as the chunks arrived?

```text
Input bytes → Chunk plan → Incremental UTF-8 decoding
                                      │
                  ┌───────────────────┼───────────────────┐
                  ▼                   ▼                   ▼
           Raw text scanner    SSE / NDJSON frames    Adapter or
                               and provider events    saved deltas
                  └───────────────────┼───────────────────┘
                                      ▼
                             Assemble by (choice, index)
                                      │
Baseline or final snapshot ──────→ Compare calls and JSON fields
                                      │
                                      ▼
                          CLI · Browser · JSON · JUnit · Repro
```

## Modules

| Module | Responsibility |
| --- | --- |
| [model.py](../streamcheck/model.py) | Decode strict JSON, load cases, infer the format and normalize non-streaming responses. |
| [chunks.py](../streamcheck/chunks.py) | Partition bytes deterministically, buffer split UTF-8 sequences and map offsets to chunks by binary search. |
| [raw.py](../streamcheck/raw.py) | Parse complete inputs and scan streaming text with an independent state machine. |
| [wire.py](../streamcheck/wire.py) | Frame decoded lines, track provider events and validate terminators and completion snapshots. |
| [inspect.py](../streamcheck/inspect.py) | Collect fragments by call, assemble arguments and report differences at individual fields. |
| [locations.py](../streamcheck/locations.py) | Map JSON Pointers through nested argument strings, provider envelopes and frame boundaries to the original byte ranges. |
| [sweep.py](../streamcheck/sweep.py) | Generate ordered single-split partitions and group adjacent byte offsets with the same diagnostic signature. |
| [adapter.py](../streamcheck/adapter.py) | Run explicitly selected local scripts and replay recordings with boundary fingerprints. |
| [engine.py](../streamcheck/engine.py) | Choose a baseline, run a replay and minimize chunk boundaries within a trial budget. |
| [compare.py](../streamcheck/compare.py) | Check whether two runs are comparable and identify changes in their diagnostics. |
| [reports.py](../streamcheck/reports.py) | Load the corpus and experiments, build HTML and JUnit reports and generate regression tests. |
| [server.py](../streamcheck/server.py) | Serve local resources and validate incoming requests and size limits. |
| [static/](../streamcheck/static) | Render the timeline, call comparison, events and source highlights in the browser. |

## Invariants

1. **Preserve the bytes.** A partition changes only the cut points. Concatenating decoded fragments must reconstruct any valid input. On malformed UTF-8, keep the valid prefix and report the original byte offset.
2. **Keep the two parsing paths independent.** The streaming scanner tracks tags, the root value, open objects, delimiters, closing tags and the end of input. A bracket stack and separate quote and escape flags prevent braces in strings from closing a call. The batch path uses the standard JSON decoder independently of scanner state.
3. **Separate transport from framing.** A network chunk may contain a partial event or several events. An empty line dispatches an SSE event. Join its `data` lines before interpreting the provider payload. Report a truncated final frame.
4. **Identify calls by `(choice, index)`.** Multiple calls can share a name. Append deltas only to their own slot, then parse the assembled argument JSON. Keep the fragments for inspection and cross-check final snapshots separately.
5. **Compare types before values.** Walk objects, arrays and scalars recursively. Python considers `True == 1`, but the two JSON values have different types. Diagnostic signatures include the code, choice, index and field path.
6. **Minimize the partition.** First try removing all interior cuts. If the signature changes, remove smaller groups of cuts. Each trial starts with a fresh parser and the original bytes. The default budget is 64 attempts. Changing an upstream recording requires a live adapter.
7. **Keep detection and source positions separate.** A frame can arrive over many chunks. Record the byte spans of its data lines and the path to each argument delta. After comparison, walk the validated JSON along the affected paths. Map each character range back through JSON escapes and UTF-8 to the original bytes, skipping SSE prefixes. Matching by path prevents an identical value in another call from being selected.
8. **Check the lifetime of a call.** For Responses streams, track the owner of each item ID and the identity of each output index. Check the final array for missing calls in both directions, even with an independent baseline. Once a completion event has established that a call is missing, retain its first diagnostic through the final comparison.

## Cost and limits

The native path scans the input in order and looks up chunk numbers by binary search. Replay retains the original bytes, cut positions, call fragments, capped event previews and findings. The trace pass revisits affected arguments and frames, then discards temporary origin records. The browser walks the sorted ranges and chart groups together and renders up to 64 marks on the current page.

An N-byte scan runs one control and N − 1 two-chunk trials. For a linear parser this takes quadratic time. Adapter cost also includes process startup and the upstream implementation. The summary API consumes an iterator. A standalone HTML report stores every trial for offline replay, so exported size can also grow quadratically. See the [resource limits](format.md#resource-limits).

The loopback service exposes a fixed set of routes, checks Host and Origin and accepts only JSON submissions. Standalone reports escape HTML-sensitive characters in embedded data. The UI renders captured values as text. The local service has no authentication or TLS. Keep it on the local machine and avoid exposing the port through a public proxy.

## Tests

| Suite | Coverage |
| --- | --- |
| [test_core.py](../tests/test_core.py) | Multibyte characters, nested objects, escapes, repeated names, type changes, malformed inputs, exhaustive single cuts and randomized arguments |
| [test_wire.py](../tests/test_wire.py) | Protocol lifecycles, interleaving, truncated frames and independent variation of argument delta widths and transport chunks with Hypothesis |
| [test_lifecycle.py](../tests/test_lifecycle.py) | Item identity, missing final calls, duplicate terminators, empty legacy fields and cross-request comparison options |
| [test_locations.py](../tests/test_locations.py) | Source reconstruction across escapes, surrogate pairs, multiline frames, envelope variants and interleaved calls with identical arguments |
| [test_sweep.py](../tests/test_sweep.py) | Control accounting, contiguous intervals, one trial per cut, recording baselines and consistency across CLI, JSON, JUnit, HTTP and HTML |
| [test_compare.py](../tests/test_compare.py) | SDK comparisons, counterexamples for merge detection, missing-call byte ranges and all 114 xLAM runs |
| [test_cli.py](../tests/test_cli.py) | Subprocess exit codes, saved replays, adapter timeouts, JSON Schema, JUnit and generated tests |
| [test_server.py](../tests/test_server.py) | Loopback requests, static resource boundaries, input validation and report downloads |
| [ui_smoke.py](../tests/ui_smoke.py) | Browser import, replay, strategy changes, experiments, report downloads and reopening, mobile layouts and special characters |

See [validation](validation.md) for the commands and measured results.
