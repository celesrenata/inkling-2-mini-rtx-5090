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
## Time estimates (ESTIMATES, nothing measured here)
Model: prefill 4,000 tok/s, decode 150 tok/s, 1,000 answer tokens, 5 s overhead per request, 30 s per server or engine start. `inkling2-quality list` prints it. Sources: Basalt authors' 4,110 tok/s at 400K, our 524K prefill 114 s, decode 173 tok/s at 131K and 108 at 400K (`docs/models/inkling2.md`, `kv-precision.md`).
| Profile | Estimate per KV format | Per test (min) |
|---|---|---|
| smoke | 790 s (13 min) | needle 1.3, crossfile 3.3, contradiction 2.6, toolcall 2.6, codeedit 2.0, kld 0.3 |
| full | 9,791 s (163 min) | needle 11.6, crossfile 61.6, contradiction 36.9, retention 5.3, toolcall 32.1, codeedit 11.2, kld 3.4 |
The earlier plan guessed 1 to 1.5 h for the full profile; the item counts above at this per-request model give 2.7 h per KV format. The fp8 noise-floor rerun adds another full fp8 pass. If that is too long, reduce `--context` or `--tests`, or cut crossfile counts in `profiles.ITEMS`; the gates' validity rule needs >= 300 pooled G1 items (the full plan has 428).
## Limits
- Tool calls (test 5) are scored from the server's parsed OpenAI `tool_calls`. The server also accepts drifted forms (XML `<invoke>`, unclosed blocks), so a recovered call is indistinguishable from a clean one.
- Thinking cannot be switched off on Inkling (`docs/models/inkling2.md`); every answer needs `max_tokens` >= 2048 (needle, crossfile, toolcall, retention 2,048; contradiction 3,072; codeedit 4,096).
- Token counts. Without `--basalt-root` and a real pack the counter is approximate (chars/3.4, flagged in results); builders then hit the target within +-2% of the approximate count only. Exact mode (Basalt `tools/tokenizer.py` built from the pack's tokenizer sections, needs `regex`) is untested here, and test 7 requires it. Check `calibrate` on the host before a run.
- Corpus files such as `inkling2.py` contain literal `<|message_model|>` style strings, so some prompts carry those as plain text inside code. The server may tokenize them as special tokens. This affects both KV formats equally and is untested.
- Code-edit tests and mutants are authored here (10 tasks; `wrong_default` mutants exist for one task only; one task has exactly 2 mutants). They are small by design.
- `--seed` and temperature 0 give the same prompts for both formats. They do not make the engine deterministic; the fp8 rerun measures that.
- Server-side sampling seed behaviour at temperature 0 is not verified.
- One run per format per prompt. Discordance, and so power, is measured, not assumed, only after the noise-floor run.
## Open points for the user
1. Margins (5 pp composite, 10 pp per test, G4 thresholds): confirm or change before the run, not after.
2. Mandatory set (tests 1, 2, 3, 5, 6, 7) and optional (4, 500K).
3. Whether the full profile at about 2.7 h per format is acceptable, and which NVFP4 reader build (`basalt-nvfp4kv`, or `-readerA|B|C|D1|D2`, env `BASALT_NVFP4_READER`) is the one being judged.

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

Harness issues found:
- `results.json` stores scores but not the model's answer text or the stop reason, so a truncated reply and a wrong answer look the same. Add `end` (stop or length) and the answer to each item.
- The KLD test returned `capacity_refused` for both formats at 32K (G4 not exercised). Cause not yet investigated.
- Smoke needle uses the cluster of one prompt as 8 items; the cluster bootstrap correctly treats them as one, which is why the lower bound is so wide.
