# Long-context quality harness (fp8 vs NVFP4 attention KV)
Tool: `tools/inkling2-quality/inkling2-quality` (Python 3 stdlib only). Question it answers: does NVFP4 attention KV lose long-context quality against fp8 on Inkling 2 Mini, by more than a margin fixed before any result exists.
**Nothing here ran on a GPU. No quality result exists.** What exists is code plus `selftest` (CPU only: mock chat server, fake engine, toy tokenizer). The exact Inkling tokenizer path, the real server and the real engine are untested. Run steps are in `quality-run-plan.md`.
## Design
- Paired. One prompt set, same text (sha256 recorded), temperature 0, same seed, same `--max-context`, same engine args. Only the build and `--kv` differ.
- Tests 1-6 go over HTTP to Basalt's `serve.server` (one start per run), test 7 over the raw engine `--serve` score path (one start per run). Command lines, env (`BASALT_NVFP4_READER`), build store path, host and prompt hashes are stored in `results.json` and `summary.md`.
- `results.json` is written after every prompt. Re-running `run` with the same `--out` resumes if the run signature (kv, profile, contexts, max-context, seed, engine bin, pack, engine args, item plan) matches, and refuses otherwise.
- A request the build refuses for capacity is recorded as `capacity_refused`, excluded from both sides of the pairing and listed. It is not a failure.
- No LLM judge anywhere. Every scorer is a string, JSON, AST or unit-test check against truth built into the prompt.
- Pairing is by (test, item id) and the prompt hash must match; `compare` refuses different seeds, `--max-context`, or hashes.
## Pre-registered gates (proposed; the user confirms)
Constants live in `iq/report.py`; the table copies them.
| Gate | Definition | Pass rule |
|---|---|---|
| G1 composite | pooled items of tests 1, 2, 3, 5, 6; paired cluster bootstrap (resample prompts, 10,000 reps, fixed seed) of Delta = nvfp4 - fp8 | one-sided 95% lower bound >= -5.0 pp (`G1_MARGIN_PP`) |
| G2 per test | each of those tests alone, same bootstrap; exact conditional binomial on discordant pairs as cross-check | lower bound >= -10.0 pp (`G2_MARGIN_PP`) |
| G3 contradiction | recall as G2; false-positive rate Delta | recall lower >= -10.0 pp and FP upper <= +10.0 pp |
| G4 teacher-forced | test 7, each context 32K..256K, nvfp4 vs fp8 | mean KLD <= 0.0100; top-1 agreement >= 95.0%; KLD(256K) <= 2x KLD(32K) |
| Validity | full profile | >= 300 pooled G1 items, fp8 score >= 70% on each gated test, fp8 rerun noise floor given |
Verdict: FAIL = any gate violated (takes precedence). INCONCLUSIVE = no gate violated but validity fails. PASS = all gates hold and validity holds. The smoke profile prints `SMOKE: no verdict` and never PASS or FAIL (gate lines still print).
Justification:
- 5 pp composite. Measured short-context loss of nvfp4 vs fp8 is 0.62 pp top-1 (96.43% vs 97.05%) and +54% mean KLD (0.00431 to 0.00665) (`kv-precision.md`, 512-token wikitext, vs a BF16-dequantised base). Granite's int4-vs-int8 loss was 7.5 pp requirement recall and 17 pp contradiction recall (`/tmp/granite-ref` `docs/kv-k5v4.md`), recovered by K5. 5 pp is several times the short-context flip rate and below the Granite recall loss. It is a judgment call; the user decides if it is too tight or loose.
- 10 pp per test. Single tests have tens of items. The paired SE is about sqrt(d/n) with d the discordant fraction; n=60, d=0.10 puts the one-sided 95% bound about 6.7 pp below the estimate. A tighter margin would fail on noise. 10 pp is still below Granite's 17 pp.
- Power for G1, assumed discordance until the noise-floor run measures it. `inkling2-quality power --n 300 --discordance 0.08 --margin 5` prints (normal approximation): SE 1.63 pp, bound 2.69 pp below the estimate; true loss 0 passes 92.2%, loss 4 pp is flagged FAIL 84.9%, loss 5 pp FAIL 95.0%. (The planning note said 98% for loss 0; the computed value is 92.2% and is the one to trust.)
- G4 is provisional. We have KLD vs a BF16 base at 512 tokens, not nvfp4-vs-fp8 at depth. 0.0100 is about 1.5x nvfp4's short-context KLD (0.00665). 95% top-1 leaves about 1.4 pp under nvfp4's short-context top-1. The 2x depth rule catches error that grows with context. The fp8-vs-fp8 rerun KLD is reported next to the gate as the floor.
- Mandatory: tests 1, 2, 3, 5, 6, 7. Optional or diagnostic: test 4 (retention, few items per prompt, noisy, reported with a bound, not in G1) and the 500K tier.
## Tests (all deterministic from `--seed`)
| # | Test | Full profile items | Scorer |
|---|---|---|---|
| 1 | multi-needle: real code files as filler, 8 targets + 8 look-alike distractors (near names, same-shape constants), stratified depth deciles, 4 note formats | 19 prompts (32K x6, 64K x6, 128K x4, 256K x3) = 152 needles | exact code on the asked project's line; distractor confusion and depth recorded |
| 2 | cross-file: constant in file C, default in B, call site in A, >= 25% depth apart, decoy copies with other values; 2- and 3-file questions | 40 x 32K/64K/128K | exact normalised literal; truth by construction |
| 3 | contradiction (Granite-style): 12 numbered requirements, change requests later, 2-4 planted conflicts, consistent controls, near-miss numbers; JSON answer | 24 x 32K/64K/128K | recall, precision, false-positive rate vs planted truth; unparsable JSON = no answer |
| 4 | instruction retention (optional): system rules (prefix, suffix, banned word), 6 scripted compliant long turns | 16 conversations x 3 rules, 32K | regex per rule on the final reply |
| 5 | tool call: 6 OpenAI tool schemas, long history of assistant calls and big tool results; one call needs an argument from far back | 30 x 32K, 30 x 128K | parsed `tool_calls`: exactly one call, name in set, JSON object args, schema valid, arg equals truth or a verbatim substring of the source result (<= 2x its length) |
| 6 | code edit: 10 stdlib-only functions from the corpus, AST mutants (comparison flip, off-by-one, wrong default, swapped operands) that fail the unittests, failing output shown | 16 x 32K, 8 x 128K | first ```python block spliced by function name, `unittest` in a subprocess (20 s timeout, empty env, temp dir) |
| 7 | teacher-forced KLD: one stream per context: real code, then a 1,536-token verbatim copy of a segment from 10% depth, then 1,536 unseen tokens; last 3,072 rows scored | 32K, 64K, 128K, 256K (500,000 optional) | KLD(fp8 \|\| nvfp4) over top-256 plus leftover bucket, top-1 agreement, delta NLL, 64-row block bootstrap; by region (copy, unseen) |
Smoke profile (32K only): 4 needle prompts, 10 crossfile, 8 contradiction, 8 toolcall, 6 codeedit, 1 KLD stream with 1,024 scored rows (all in the unseen region), hard `--budget-seconds 900`. Smoke is a plumbing check, not evidence.
Corpus: 259 MIT `.py` files, 3,773,774 bytes (cap 4 MiB), `corpus/MANIFEST.json` has repo, rev, license, sha256, bytes per file. Basalt rev `6035661e...` (MIT, (c) 2026 Jesús Gulfo, `serve/` and `tools/`), Qwen repo rev `3f259077...` (MIT, (c) 2026 Masahiro Kiyota, `scripts/`). Licenses are in `corpus/LICENSES/`. Regenerate with `python3 -m iq.vendor` from the tool dir. The code-edit unittests are authored here (MIT, `codeedit/PROVENANCE.md`); the 10 functions are copied unchanged from the corpus. For the 500K tier builders cycle files under distinct seeded header paths; filler never repeats needle or answer text.
### Test 7 scoring path
`BIN --serve --model PACK --gpu 0 --max-context N --kv KV --ppl-out ROWS`, wait for `READY`, send `GEN 1 score=FIRST score_top=256 ids`, wait for `DONE` (`ERR` = refusal), `QUIT`. Ids before FIRST are prefilled normally; later ones are teacher-forced through decode, so scored rows read the KV format at full depth. `score_top=0` is never used (200,058 floats per row). A missing id in one top-256 list gets that list's smallest listed logprob (an upper bound) and is counted. The `pos`/target alignment is checked on the first row. Source: Basalt `docs/precision/quality-suite.md`, `tools/quality_suite/basalt_score.py`, `ppl_gate.hpp`, read, not run.
## Time estimates (ESTIMATES; speeds measured in the 2026-11-27 smoke run, nothing else measured)
Model: prefill 18,800 tok/s (smoke `server.log`, 33K prompts, 18,300 to 19,400), decode 450 tok/s (same logs, 420 to 560 per request), 800 answer tokens per request (smoke mean 590 at the old 2,048 cap, raised for the 6,144/8,192 caps), 0.5 s overhead per request, 30 s per server or engine start. `inkling2-quality list` prints it. The speeds are for 32K on an idle card. Deeper contexts are not measured: earlier figures were decode 173 tok/s at 131K and 108 at 400K (`docs/models/inkling2.md`, `kv-precision.md`), so 64K to 256K requests will run slower than this table. With decode at 173 tok/s and prefill halved for contexts above 64K the full profile comes to about 51 min of requests instead of 34.
| Profile | Estimate per KV format | Per test (min) |
|---|---|---|
| smoke | 209 s (3.5 min); measured 133 to 143 s for the 37 prompts | needle 0.3, crossfile 0.7, contradiction 0.5, toolcall 0.5, codeedit 0.4, kld 0.1 |
| full | 2,077 s (35 min) | needle 2.4, crossfile 12.7, contradiction 7.6, retention 1.1, toolcall 6.6, codeedit 2.3, kld 0.9 |
The earlier estimate (150 tok/s decode, 4,000 tok/s prefill, 5 s overhead) gave 163 min; the measured speeds are about 3x and 4.7x faster, so the full profile is about 35 min per KV format (up to about 55 min with the slower deep-context speeds). A reply that runs to its cap costs about 14 s at 6,144 tokens and 18 s at 8,192, so a few truncations change the total by seconds. The fp8 noise-floor rerun adds another full fp8 pass. The gates' validity rule needs >= 300 pooled G1 items (the full plan has 428).
## Limits
- Tool calls (test 5) are scored from the server's parsed OpenAI `tool_calls`. The server also accepts drifted forms (XML `<invoke>`, unclosed blocks), so a recovered call is indistinguishable from a clean one.
- Thinking cannot be switched off on Inkling (`docs/models/inkling2.md`); `max_tokens` is 6,144 for needle, crossfile, toolcall and retention and 8,192 for contradiction and codeedit (the 2,048 cap truncated a reply in the smoke run while fp8 used 1,055 tokens on the same prompt). The default `--max-context` is the largest context plus 9,216. A reply that still hits the cap is stored with `finish_reason: length`; see Truncated replies.
- Token counts. Without `--basalt-root` and a real pack the counter is approximate (chars/3.4, flagged in results); builders then hit the target within +-2% of the approximate count only. Exact mode (Basalt `tools/tokenizer.py` built from the pack's tokenizer sections, needs `regex`) is untested here, and test 7 requires it. Check `calibrate` on the host before a run.
- Corpus files such as `inkling2.py` contain literal `<|message_model|>` style strings, so some prompts carry those as plain text inside code. The server may tokenize them as special tokens. This affects both KV formats equally and is untested.
- Code-edit tests and mutants are authored here (10 tasks; `wrong_default` mutants exist for one task only; one task has exactly 2 mutants). They are small by design.
- `--seed` and temperature 0 give the same prompts for both formats. They do not make the engine deterministic; the fp8 rerun measures that.
- Server-side sampling seed behaviour at temperature 0 is not verified.
- One run per format per prompt. Discordance, and so power, is measured, not assumed, only after the noise-floor run.
## Open points for the user
1. Margins (5 pp composite, 10 pp per test, G4 thresholds): confirm or change before the run, not after.
2. Mandatory set (tests 1, 2, 3, 5, 6, 7) and optional (4, 500K).
3. Whether the full profile at about 35 min per format (estimate) is acceptable, and which NVFP4 reader build (`basalt-nvfp4kv`, or `-readerA|B|C|D1|D2`, env `BASALT_NVFP4_READER`) is the one being judged.

## Smoke run, 2026-11-27 (first GPU use of the harness; `results/2026-11-27-quality-smoke/`)
Builds: pinned `basalt` (fp8) and `basalt-nvfp4kv` (PR #702, legacy reader). 32K context, seed 1234, `--max-context 267264`, 37 prompts, 133 to 143 s per format. This is a plumbing check; the harness prints "no verdict" for it and the validity gate (300 items, noise floor) is not met.

| Test | items | fp8 | nvfp4 |
|---|---:|---:|---:|
| needle | 32 | 96.9% | 75.0% |
| crossfile | 10 | 90% | 90% |
| contradiction | 8 | 100% | 100% |
| toolcall | 8 | 100% | 100% |
| codeedit | 6 | 100% | 100% |

`compare` reports G1 FAIL and G2 needle FAIL on these numbers, but all 8 lost needle items come from one prompt (`needle-32-000`, all eight needles scored 0, no distractor confusion). The nvfp4 server log shows that request ended with `end=length` at tg=2048, the `max_tokens` cap (Inkling cannot switch thinking off). The same prompt ended with `end=stop` after 1,055 tokens on fp8. So the loss is one generation cut off by the 2,048-token cap, not a measured retrieval failure. It is still one of four prompts and unexplained: whether NVFP4 makes reasoning longer on average is not shown by one case. The full profile and the fp8 rerun noise floor are needed before reading anything into needle accuracy.

Harness issues found (the first two are fixed, see the sections at the end):
- `results.json` stored scores but not the model's answer text or the stop reason, so a truncated reply and a wrong answer looked the same.
- The KLD test returned `capacity_refused` for both formats at 32K (G4 not exercised).
- Smoke needle uses the cluster of one prompt as 8 items; the cluster bootstrap correctly treats them as one, which is why the lower bound is so wide.

## Truncated replies (harness fix after the smoke run)
Each item in `results.json` now has `answer` (the reply text, cut at 4,000 characters, `answer_truncated` says if it was; a tool-call reply with no text stores the `tool_calls` JSON), `finish_reason` (`stop`, `length`, `tool_calls`) and `completion_tokens`. A `finish_reason` of `length` means the reply hit `max_tokens`: a harness-limit event, not evidence about retrieval. `summary.md` and `compare` report the count of `length` replies per format and per test, and for each test the score including and excluding truncated replies (`compare` drops a pair when either side was truncated). The gates G1 to G3 still use all items; read the excluded column before interpreting a loss. Results written before this change have no `finish_reason` and count as not truncated.

## KLD `capacity_refused` at 32K (smoke run): cause
Decided from the logs, not by a GPU run. Both `engine.log` files show the engine's own start line: fp8 `KV pool: 178 MiB, 8192 positions across the 1 slot ... one slot can reach 8192`, nvfp4 `KV pool: 178 MiB, 12280 positions ... one slot can reach 12280`. The card plan line shows only 8.69 GiB (fp8) and 8.88 GiB (nvfp4) free at start, with 2,026 of 3,072 experts held in host RAM. Basalt sizes the Inkling KV pool from the VRAM left after weights and scratch (`docs/design/batching.md`, "The KV pool"), and `--max-context 267264` only sets the address range each cache reserves; it does not size the pool. The KLD stream is 32,768 tokens and is prefilled and teacher-forced in one request, which needs 32,768 positions in the pool. The pool held 8,192 and 12,280, so the engine refused the request (`kv_back` refuses when the pool is short). The chat tests passed at 33K, so the server path must handle a 33K prompt with this pool (it parks and trims conversations); how it does that was not checked.
Why only 8 to 9 GiB was free on a 32 GB card is not in the logs. Something else held VRAM during the smoke run. Not verified.
What is not known: the exact `ERR` text. The harness did not save it (the entry had no message field and `engine.log` is stderr only), so "refused because the pool is short" is an inference from the pool line and the batching design doc, not a quoted message. The harness now stores the engine's `ERR` line in the refused entry (`message`), the pool size (`kv_pool_positions`, `n_tokens`) and a `cause` sentence when the stream is longer than the pool, prints the pool line and a warning before scoring, and carries these into the G4 section of `compare`. Next run: free the card before the KLD stage (stop other VRAM users) so the pool can hold the context, and read the stored `message`. Whether `--engine-arg=--no-kv-pool` would fit in the VRAM left is not known (it sizes the pool for every slot at the whole `--max-context`, 267,264 positions here) and was not tried.
Selftest: `iq/tests/selftest_fix.py` (group `fix`) parses the two real pool lines, and checks that a refused entry gets the message and cause from a fake engine whose log has a pool line.

## Full run, 2026-11-27 (`results/2026-11-27-quality-full/`)
Builds: pinned `basalt` (fp8) and `basalt-nvfp4kv` (legacy reader; d1 is bit-identical, so these quality results hold for d1). Seed 1234, `--max-context 267264`, contexts 32K to 256K, 404 gated items. Runs took 2,350 s (fp8) and 2,418 s (nvfp4), plus the fp8 rerun. Verdict printed by `compare`: **FAIL**.

| Gate | Result | Reading |
|---|---|---|
| G1 composite | delta -1.49 pp, lower bound -7.83 (need >= -5.0) | FAIL: point estimate small, bound too wide to prove non-inferiority |
| G2 needle | delta -0.78 pp, lower -20.31 | FAIL on width: 17 worse vs 16 better items, p_loss 0.50, i.e. no detectable difference. 16 truncated replies on each side; excluding them both score 99.0% |
| G2 crossfile | delta -4.17 pp, lower -8.33 | pass. 8 worse vs 3 better (p_loss 0.11); excluding truncated: 98.2% vs 96.5% |
| G2 contradiction, toolcall, codeedit | identical, 100% both | pass |
| G3 contradiction recall / false positives | 0 change | pass |
| retention (not gated) | 97.9% both | |
| G4 teacher-forced nvfp4 vs fp8 | KLD 0.00636 / 0.00862 / 0.00509 / 0.01002 at 32K / 64K / 128K / 256K; top-1 98.4% to 98.9%; growth 1.58x | FAIL by 0.00002 at 256K on the 0.0100 limit; top-1 and growth pass |
| Noise floor | fp8 rerun KLD 0.00000, top-1 100% at every depth | the engine is deterministic, so every G4 difference is from NVFP4 |

What it says: on these tests NVFP4 shows no loss on contradiction, tool calls, code edits or retention, and no measurable loss on needle retrieval. Crossfile shows a possible small loss (about 2 to 4 pp) that is not significant. Teacher-forced divergence is about 1.5x the short-context wikitext value and lands on the pre-registered 0.0100 limit at 256K. The FAIL comes from the pre-registered bounds and the G4 edge, not from a large measured loss. More items (to tighten G1/G2) would decide it either way; the margins stay as fixed.

## Quality runs, 2026-11-28 (`results/2026-11-28-quality-q3/`)
Full profile, seed 1234, `--max-context 267264`, 404 gated items, `BASALT_NVFP4_READER=d1`. The engine is deterministic (fp8 rerun floor KLD 0 at every depth), so every difference is caused by the change under test.

### FP8 prompt attention (`BASALT_PROMPT_ATTN=fp8` vs `f16`, same build `basalt-prefill`, `--kv nvfp4`)
Printed verdict: **FAIL**, from G2 codeedit only.

| Gate | Result |
|---|---|
| G1 composite | +2.72 pp, lower bound -0.26: pass |
| G2 needle / crossfile / contradiction / toolcall | +7.03 / +2.50 / 0 / 0 pp: pass |
| G2 codeedit | -4.17 pp (1 item worse of 24, 0 better), lower -12.50: FAIL |
| G3 | pass |
| G4 teacher-forced KLD vs f16 prompt attention | 0.00875 / 0.00829 / 0.00488 / 0.00776 at 32K / 64K / 128K / 256K; top-1 98.6 to 99.0%; growth 0.89x: pass |

The single codeedit loss is a reply that hit the token cap (excluding truncated replies, codeedit is 100% vs 100%). FP8 also had fewer truncated replies overall (11 vs 20), which is where the needle gain comes from. No measured loss; the FAIL is one truncated reply against a 24-item test.

### NVFP4 KV with writer `f6` vs fp8 KV
Printed verdict: **FAIL**, on bounds.

| Gate | Result |
|---|---|
| G1 composite | -0.74 pp, lower bound -5.54 (need >= -5.0): FAIL by 0.54 pp |
| G2 needle | 0.00 pp, 9 worse / 9 better, lower -13.28: FAIL on width |
| G2 crossfile | -2.50 pp, lower -6.67: pass |
| G2 contradiction / toolcall / codeedit, G3 | identical: pass |
| G4 | 0.00623 / 0.00797 / 0.00528 / 0.00956; top-1 98.6 to 99.1%: pass |

Compared with the legacy writer (G1 -1.49 pp, bound -7.83; G4 fail at 256K), `f6` moves every number the right way and passes G4. Excluding truncated replies, needle and crossfile are identical to fp8 (99.0% and 98.2%). The remaining FAIL is the width of the bound on 404 items, not a measured loss.
