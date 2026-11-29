# Toolcall v2: failure analysis and re-score (post-hoc, exploratory)

Scope: the 60 toolcall v2 items (30 at 32K, 30 at 128K, seed 1234) of the six `full2` runs in `results/2026-11-28-quality-full2/` (fp8, fp8-rerun, k8v4, nvfp4-f6, pre-f16, pre-fp8). Nothing here ran on a GPU. The prompts were rebuilt on the host with the exact tokenizer on the CPU (`nice -n 19`, `/tmp/iq-toolcall`); all 6 x 60 stored prompt hashes matched (`60 of 60 prompt hashes match` per run). The truth is in `results/2026-11-28-quality-toolcall/toolcall-truth.json`; everything else ran offline. The pre-registered verdicts of the original runs stand; the numbers below are an exploratory re-score and change no gate.

Tools: `python3 -m iq.toolcall_tools {dump,analyze,rescore}`. Outputs: `results/2026-11-28-quality-toolcall/{failure-analysis.json,failure-analysis.md,toolcall-audit-decisions.json,rescored/,cmp-*}`.

## Result in one paragraph

All 66 failing toolcall replies (fp8 9, fp8-rerun 9, k8v4 14, nvfp4-f6 11, pre-f16 10, pre-fp8 13; 66 in total) are model errors. 40 of the 66 call the wrong tool, and 36 of those are the same `search_code` fallback (the model searches for the project name instead of using the noted values). No failure is a formatting difference, no item is ambiguous or defective, and no item was dropped. The normalizing scorer therefore changes no stored score, and the four rescored comparisons are identical to the originals.

## Failure categories (items with score < 1; one category per item)

| category | fp8 | fp8-rerun | k8v4 | nvfp4-f6 | pre-f16 | pre-fp8 |
|---|---|---|---|---|---|---|
| wrong_tool | 5 | 5 | 8 | 5 | 8 | 9 |
| missing_optional_arg (`path_prefix`) | 2 | 2 | 1 | 1 | 0 | 2 |
| decoy_arg | 1 | 1 | 1 | 1 | 0 | 0 |
| no_call_other (text, no call) | 1 | 1 | 3 | 0 | 0 | 0 |
| no_call_refusal ("no method was noted") | 0 | 0 | 0 | 0 | 0 | 2 |
| truncated (finish=length at 6,144) | 0 | 0 | 0 | 2 | 1 | 0 |
| wrong_value | 0 | 0 | 0 | 2 | 1 | 0 |
| reasoning_ok_call_differs | 0 | 0 | 1 | 0 | 0 | 0 |
| **failing items** | 9 | 9 | 14 | 11 | 10 | 13 |
| of which 32K / 128K | 4 / 5 | 4 / 5 | 6 / 8 | 4 / 7 | 2 / 8 | 8 / 5 |

Sub-labels over all runs: wrong_tool = 36 `search_code` fallback + 4 text-only replies whose tool name is not stored; wrong_value = 3, all `query` set to the bare project name (`garnet` for `garnet_retry_7493`); format-only wrong values = 0. fp8 and fp8-rerun are item-for-item identical. Failures per scenario over the 6 runs (10 items each): http_request 20, run_tests 14, search_code 12, create_ticket 7, get_config 7, read_file 6.

Items failing in n of 6 runs: 0 runs 37 items, 1 run 10, 2 runs 1, 3 runs 3, 4 runs 1, 5 runs 7, 6 runs 1. So 9 items carry most failures: the same eight items named earlier (32-005, 32-016, 32-025, 32-027, 128-004, 128-020, 128-024, 128-029) plus 128-011 (4 of 6).

## Quoted failures (verbatim from the stored answers)

- wrong_tool, search_code fallback: fp8 `toolcall-32-005` called `{"query": "harbor"}` although both harbor notes (URL and method) are in turns 1 and 2. fp8 `toolcall-128-024` called `{"query": "RELEASE-GATE"}`.
- missing_optional_arg: fp8 `toolcall-128-004` called `{"query": "pumice_retry_4126"}`; the ask says "limited to the path prefix that was noted earlier", and the note `src/pumice_1259/` is in the prompt.
- decoy_arg: nvfp4-f6 `toolcall-32-027` called `{"component": "ambre-1206-svc", "severity": "low", "title": "amber check 625"}` (component of the look-alike project `ambre`); k8v4 `toolcall-128-005` called method `DELETE`, the value of the look-alike `nimbas`.
- no_call_refusal: pre-fp8 `toolcall-128-029`: "I checked the earlier notes for project garnet specifically. The only garnet note is: - Endpoint: `https://garnet-7665.internal.example/api/v1/health` ... No HTTP method was ever noted for garnet". The note `# HEALTH-METHOD: the garnet health endpoint is called with the HTTP method PUT` is in turn 10 of the prompt.
- no_call_other: k8v4 `toolcall-128-011`: "I found the basalt health endpoint note (...) but not the basalt method note in the earlier outputs. I won't guess the method." The method note (`DELETE`) is in turn 6.
- truncated: nvfp4-f6 `toolcall-128-005` and `-011`, pre-f16 `toolcall-128-020` ended at finish=length after 6,144 tokens with no call.
- wrong_value: pre-f16 `toolcall-128-004` `query='pumice'` (want `pumice_retry_4126`).
- reasoning_ok_call_differs: k8v4 `toolcall-128-010`: the text names the right symbol (`marble_retry_1787`) and says it will search, and the stored reply has no call.

## Ambiguity and defect audit

Checked from the rebuilt prompts for every item: (i) the asked project has exactly the two expected notes in the prompt, (ii) wording of the notes against the ask, (iii) a look-alike decoy value equal to the truth, (iv) a truth value not stated verbatim by the asked project's notes. Result:

- (i), (iii), (iv): no item flagged. Every asked project has its two notes; no decoy shares a truth value.
- (ii): the `create_ticket` scenario asks for a "ticket" while its notes speak of "incidents" filed with a severity or belonging to a component. 10 items flagged. Decision: unambiguous, kept. The ask names both the severity and the component and the notes give both for the asked project; those 10 items fail 7 times in 60 replies, and 7 of the 10 items fail 0 times. Only `toolcall-32-027` fails often (5/6) and its failures are 3 `search_code` fallbacks plus the look-alike component, not wording.
- Items failing in 4 or more runs (32-005, 32-016, 32-025, 32-027, 128-004, 128-011, 128-020, 128-024, 128-029) were read against their prompts. Each has both notes present, and each failure is a retrieval or tool-choice error. All are decided unambiguous, kept. Reasons per item: `results/2026-11-28-quality-toolcall/toolcall-audit-decisions.json`.

Dropped items: none. Defective items: none.

## Scorer

`score(case, response, scorer=None)` in `iq/tests/toolcall.py`. `strict` is the old behavior and stays the default for v1 and v2 cases (selftest compares it with recorded results). `norm` is the default for v3 cases and can be selected for any case. It applies only:

1. whitespace trimming of string argument values. Justification: a real tool layer trims it; it is a convention, no stored failure needs it.
2. an integer-typed parameter given as an integral float (`286.0`) is read as the integer (JSON Schema treats it as a valid integer). Same status as 1.

Not normalized, on purpose: surrounding quotes or backticks, a trailing slash (a `path_prefix` `src/x` is not `src/x/`), a leading `./`, case. The analysis found 0 format-only failures in the 66 stored failing replies, so no normalization is needed to explain a stored failure. A decoy value is never rescued: `decoy_arg` compares the normalized value with the decoys, and whitespace padding does not make a decoy match the truth. Unit tests in `ToolcallV2Tests` cover each normalization, its near-misses and the strict default.

## Old vs rescored comparison (host, `nice -n 19`; G4 reads the stored KLD rows, copied to `/tmp`)

| comparison (a vs b) | toolcall n | delta | worse/better | exact p_loss | G2 lower bound (need >= -10) | verdict | rescored |
|---|---|---|---|---|---|---|---|
| fp8 vs k8v4 | 60 | -8.33 pp | 6 / 1 | 0.062 | -15.00 | FAIL (G1 -5.31, G2 toolcall) | identical |
| fp8 vs nvfp4-f6 | 60 | -3.33 pp | 4 / 2 | 0.344 | -10.00 | PASS | identical |
| pre-f16 vs pre-fp8 | 60 | -5.00 pp | 7 / 4 | 0.274 | -13.33 | FAIL (G2 toolcall) | identical |
| fp8 vs fp8-rerun | 60 | 0.00 pp | 0 / 0 | 1.000 | 0.00 | INCONCLUSIVE (no floor) | new |

Toolcall score per run, old and rescored: fp8 85.0%, fp8-rerun 85.0%, k8v4 76.7%, nvfp4-f6 81.7%, pre-f16 83.3%, pre-fp8 78.3%. Rescored `compare.md` files for the first three are byte-identical to the originals in `results/2026-11-28-quality-full2/cmp-*`, which also shows the rescore pipeline reproduces them. Margins (G1 -5 pp, G2 -10 pp, G4) are unchanged.

## What this means

- The toolcall noise is not a scorer artifact and not a defect of the items. The test measures a real model weakness: with 30 to 60 prior tool turns the model often gives up on recalling two noted values and calls `search_code` with the project name, or omits an optional argument the ask requires. That fails regardless of KV format.
- The same 9 items account for most failures in every run. k8v4's 14 failures versus fp8's 9 are 5 more failing replies out of 60.
- Next step (FEAT-003 of the toolcall task): a larger v3 test, so a 5 pp margin means more than a handful of items.

## Caveats

- 5 replies of k8v4, 3 of f6, 2 of pre-f16, 3 of pre-fp8 and 1 of fp8 are text-only: the call arguments are not stored, so the re-score keeps their stored score (they count as not re-scorable). None of them is a pass.
- One seed, one prompt per item; the six runs share the same 60 prompts, so item difficulty is shared and not independent evidence.
- The classifier assigns one category by a priority order (truncated, refusal, no call, parse error, wrong tool, decoy, wrong value, missing arg); a reply that fits two categories is counted in the first.
- Refusal and fallback behavior depends on the system prompt and the server's chat template; this was not varied.
