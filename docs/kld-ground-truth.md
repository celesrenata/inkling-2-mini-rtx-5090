# KLD ground truth: exact full-vocabulary KL on one engine
Phase 1 of the outside review of the NVFP4 KV accuracy work (`nvfp4-review-brief.md`). Goal: numbers that do not depend on an approximation, taken on one binary with identical weights, expert placement and token streams. GPU steps: `kld-ground-truth-run-plan.md`. **Nothing here has run on a GPU.** The harness code (`tools/inkling2-quality/iq/kldfull.py`, `kldmatrix.py`, additions to `engine.py`, `tests/kld.py`, `cli.py`) was checked with CPU selftests only (96 tests: the 75 existing plus 21 new; see the commit message). Tags: **verified** = read from a file or measured on CPU; **estimate** = arithmetic or extrapolation; **open** = needs the GPU window.
## 1. Why the old estimator is not a bound
`iq/tests/kld.py` `row_kld(a, b)` takes the engine's top-256 text rows (`score_top=256`). For two rows it works over the union of both id lists:
- an id missing from a list gets that list's smallest listed logprob (an imputed value);
- the mass left over after the union is one bucket per side; a reference leftover below 1e-9 is dropped, a zero test leftover is floored at 1e-12.
Effects, each with a sign that depends on the data:
1. A reference id that the test row does not list has its test probability imputed as the test row's 256th probability. The true value is at most that, so the term `p log(p/q)` is understated (the estimate moves down). If the test row lost real mass on that id, the loss is missed.
2. A test-listed id that the reference does not list has its reference probability imputed as the reference's 256th probability. The true value is at most that, so `p` is overstated and the term can move either way (the estimate moves up when the imputed `p` exceeds `q`).
3. The leftover buckets lump every unlisted id into one term `l_a log(l_a / l_b)`, and the imputed probabilities are counted in the union sum, so `l_a` and `l_b` are not the true remainders.
No inequality ties the result to the true KL, so it is neither a lower nor an upper bound. **Verified on synthetic rows** (`selftest_kldfull.py`, `test_old_estimator_is_not_a_bound_in_either_direction`): over 600 random 300-id row pairs scored at K=8, the old value is below the exact value in many rows (by more than 0.01 nats in the worst) and above it in others (by more than 0.01, 0.217 nats at seed 563). Hand-built case (`test_old_estimator_misses_mass_the_test_row_lost`, 100 ids, K=4, the test row all but drops the reference's likeliest id): exact 11.654, old estimator 3.389.
At 256 ids on a real row the effects are small, because the top 256 hold nearly all of the mass, but the shipped NVFP4 G4 result was 0.00002 nats over the 0.0100 limit at 256K (`quality.md`), so any bias of that size decides the verdict. The old numbers stay in the record as they are; the point is that they cannot be read as bounds.
## 2. Exact KL from whole rows
Basalt writes a whole row when a request says `score_top=0` (pin `6035661e`, `docs/precision/quality-suite.md`, `include/basalt/program/ppl_gate.hpp` `stream_row`, read, not run): `GEN 1 score=N score_top=0 IDS` on `--serve` with `--ppl-out FILE`. Per scored position the engine appends `int64 pos`, `int32 target`, then `n_vocab` float32 values `lg[i] - lse` (log probabilities; `lse` = row max + `(float) log(sum exp(lg - max))` with the sum in double, so `lse` carries float32 rounding). `n_vocab` is 200,058 (`engine.N_VOCAB`), so a row is 12 + 4 x 200,058 = **800,244 bytes**. The rows are written with `fwrite` to the same file for every request; the harness records each request's byte range.
For reference row `a` and test row `b`, both read as float32 and widened to float64:
- Renormalise: `la = x_a - logsumexp(x_a)`, `lb = x_b - logsumexp(x_b)` (a max-shifted sum in float64). This removes the float32 rounding of `lse` from the normalisation, so `sum exp(la) = 1` to about 1e-16.
- `p = exp(la)`. **KL(a || b) = sum over i with p_i > 0 of p_i (la_i - lb_i)**, summed in float64 over all 200,058 ids. If `lb_i = -inf` where `p_i > 0` the row is +inf and is reported as such.
- top-1 agreement: `argmax la == argmax lb` (ties to the lower id). delta NLL on the target token: `la[t] - lb[t]` (= nll_b - nll_a).
"Exact" means exact for the two stored float32 rows: the reduction adds no approximation beyond float64 rounding. The engine's float32 logits and the float32 storage of `lg - lse` perturb each log probability by up to about 2e-6 (a value near -20 has a float32 spacing of 1.9e-6). That error is zero-mean per id and enters `sum p (la - lb)` through terms of size 1e-6 that largely cancel, and it is zero when the two rows are bit-identical (fp16 vs fp16 gives exactly 0). Selftest: hand values at 1e-14, agreement with an independent plain-Python `fsum` reference at 1e-12 on 30 random rows, identical rows give exactly 0.
The reference for every number below is `a` = the row from the first-named format (`P16` for fp16 KV), `b` = the candidate.
### Coarsened, still valid (cheap) variant
Let `S` be the reference row's 256 likeliest ids. Coarsen both distributions with the same partition: each id of `S` alone, and everything else as one bucket `R`. With `p_R = sum_{i not in S} p_i` and `q_R = sum_{i not in S} q_i`:
`KL_coarse = sum_{i in S} p_i log(p_i/q_i) + p_R log(p_R/q_R)`.
By the log-sum inequality (data processing: merging outcomes of both distributions in the same way cannot increase KL), **KL_coarse <= KL(a || b)**, for any choice of `S`; choosing the reference's top ids makes it tight. It also grows with a finer partition (nested sets, selftest). The old estimator differs in three ways: the test side is evaluated at the reference's ids (not at its own top-K), nothing is imputed, and the bucket is defined on the same ids on both sides. Selftest: `coarse <= exact + 1e-12` on 150 random rows for K in {1, 4, 16, 64, 256}, equality at K = V, ties at the set boundary.
The coarsened value needs the test row's probabilities at the reference's ids, which the engine only gives in binary rows, so it does not save disk. It saves nothing on CPU either: reading and `exp` over 200K ids dominate. Its use is as a cross-check: coarse/exact tells how much KL lives outside the reference's top 256. **Open point (engine):** a request that returned the test row at caller-chosen ids (or at the reference's top-K ids) would make a text-sized run valid without the 2.3 GiB per stream; the pin has no such flag and this task does not change engine kernels.
### Legacy estimator, kept for the transition
`legacy` runs `row_kld` on the top 256 (ties to the lower id) of the same binary rows. It reproduces what `score_top=256` text rows give, up to the text format's 6 decimals. `compare --estimator legacy|exact|coarse` selects which value G4 reads (default stays `legacy`, so existing verdicts do not move) and prints all three per context. The old text-row path (`rows_path`) is unchanged and only supports `legacy`.
## 3. Streaming and disk
Two rows files are read in lockstep, 8 rows at a time (`chunk`), and each row is reduced before the next chunk is read. Selftest: peak traced memory stays under a fifth of the file size on 150 rows (about 1.6 MB at 20,000 ids with `chunk=4`). At the real vocabulary, two chunks hold 2 x 8 x 800 KB = 12.8 MB plus float64 temporaries of 1.6 MB each.
| Quantity | Value |
|---|---|
| bytes per row | 800,244 |
| rows per stream | 3,072 (1,536 copy tail, 1,536 unseen tail; `kld.py` layout unchanged) |
| bytes per stream per format | 2,458,349,568 = **2.29 GiB** |
| CPU per stream (exact + coarse + legacy) | 23 s warm cache, 44 s cold: **measured** on the host CPU (24 threads, numpy, synthetic rows, 100 rows scaled to 3,072; first row set read cold) |
`kld-matrix run` stores one rows file per (depth, format) with all that depth's streams appended, plus `index.json` (byte offset, byte count, row count, stream hash per stream). `--cleanup` deletes each candidate's rows file right after its comparisons and the two references (fp16, fp8) at the end of a depth. Peak disk with `--cleanup` is the two references plus one candidate: 3 x 3 streams x 2.29 GiB = **20.6 GiB** (32K to 256K) or 13.8 GiB at 500K (no fp16). Without it: 208 GiB for the full matrix (`kld-matrix plan`). Per-row KL arrays survive in `pairs/<depth>/<ref>__<test>.json` (3,072 floats per estimator per stream), so reports and bootstrap intervals can be recomputed without the rows. `run` refuses to start if free disk is below the plan (with 5% margin).
## 4. Reference matrix
Everything in one process family: one engine binary, one pack, one set of token streams, `BASALT_NVFP4_READER=d1`, same `--max-context` per depth for every format (default depth + 5,120). Only `--kv` and `BASALT_NVFP4_WRITER` change.
| Label | `--kv` | `BASALT_NVFP4_WRITER` | Streams |
|---|---|---|---|
| `fp16` | fp16 | (none) | all seeds |
| `fp16b` | fp16 | (none) | first seed only: second launch, determinism |
| `fp8` | fp8 | (none) | all seeds |
| `nvfp4-legacy` | nvfp4 | `legacy` (= legacy+r128, the shipped writer) | all seeds |
| `nvfp4-f6` | nvfp4 | `f6` (f6+r128) | all seeds |
| `nvfp4-f6r0` | nvfp4 | `f6+r0` | all seeds |
| `k8v4` | k8v4 | (none; the rotation part is ignored for E4M3 keys, the scale part applies to V) | all seeds |
| `kivi5` | kivi5 | (none; V uses the f6 scale rule by default, no rotation; `kv-kivi.md`) | all seeds |
Pairs (`ref`, `test`): (fp16, fp16b) determinism; (fp16, fp8), (fp16, each nvfp4 writer), (fp16, k8v4), (fp16, kivi5); (fp8, each nvfp4 writer), (fp8, k8v4), (fp8, kivi5). The `kivi5` entry needs a build with patches 0016..0019 (`basalt-kivi`, `kv-kivi.md`); its pool in `kld-matrix plan` is an **estimate** (728,900 positions), not a measurement. KL is taken in the direction KL(ref || test). Streams: `kld.build_stream(depth, seed)` for seeds 1, 2, 3 (independent corpus draws: the seed enters the corpus RNG; the 10%-depth copy segment is per stream), depths 32K, 64K, 128K, 256K and 500K (500,000 tokens, `profiles.CTX_LABELS["500K"]`). Every format scores the same ids (`ids_sha256` is checked before a pair is compared).
**Depth 512K.** The measured fp8 pool is 524,288 positions (`results/2026-11-28-k8v4/cap1m-fp8.txt`), exactly 512K, so a 524,288-token stream has no margin. The default depth is therefore 500,000. `--depths 524288` can be tried; an `ERR` is recorded, not hidden.
**Capacity** (pools in the 10,248 MiB pool at `--max-context 1048576`, `cap1m-*.txt`): fp8 524,288, k8v4 616,038, nvfp4 747,110 positions (**verified**). fp16 has no measurement; 32 KiB per position against fp8's 16 KiB gives about 262,144 (**estimate**, the pool may also depend on `--max-context`, see the 34,816-position line in `nvfp4-accuracy-run-plan.md`). So fp16 KV is expected to reach 128K, to be borderline at 256K and to be refused at 500K. A refused request (`ERR`) is stored as `capacity_refused` with the engine's text and the `KV pool` log line; pairs that need that stream are listed as skipped; fp8 vs nvfp4 pairs still run at that depth, which gives the fp8-referenced ratio at 500K without fp16.
## 5. Statistics and the research target
Per pair and depth: mean of each estimator over the 3,072 rows of each stream, then pooled over streams; per-stream means are printed next to the pooled one. Interval: two-stage bootstrap clustered by stream (10,000 replicates, seed 20261129): draw streams with replacement, then, inside each drawn stream, draw 64-row blocks with replacement (rows of one stream are correlated). The ratio statistic uses the same draws for numerator and denominator. With three streams the stream-level draw has few distinct outcomes (27 ordered draws), so the interval is coarse: read the per-stream values first.
**Research target (definition):** for a candidate format `X`, at every depth,
`KL(P16 || P_X) <= 1.10 x KL(P16 || P_8)`
with `P16`, `P_8`, `P_X` from the same engine, pack, expert placement, streams and `--max-context`. The statistic is the ratio of the pooled exact means with its interval. Verdicts printed by `report`: "meets target" when the one-sided 95% upper bound of the ratio is at most 1.10; "point estimate meets, not established" when only the point estimate is; "misses target" otherwise. There is also an "all" row pooling every depth's streams. This target replaces comparisons against the dequantized llama.cpp base for the question "how close is X to fp8": that base mixes engine and KV error and has no fp16-KV baseline (`nvfp4-review-brief.md`, caveats).
Reference numbers to compare against after the run (old estimator, vs fp8 KV, not the same quantity): nvfp4 shipped 0.00636 / 0.00862 / 0.00509 / 0.01002 and k8v4 0.00481 / 0.00743 / 0.00371 / 0.00604 at 32K / 64K / 128K / 256K. The new ratio is `KL(P16||P_X) / KL(P16||P_8)`, a different baseline, so these cannot be converted.
## 6. Which build carries every KV mode
**`basalt-k8v4`** (flake attr, defined in `nix/k8v4.nix`, imported by `flake.nix` into `packages.x86_64-linux`): patches 0001 to 0006 and 0010 to 0015 on the pin `6035661e` (`patchPick (base ++ [0012 0013 0014 0015])` with `base = 0001..0006, 0010, 0011`; `patches/README.md`, "Use"). It provides:
- `fp16`, `fp8`, `int8` from the pin (`adapter.cpp` accepts `fp16` (default), `fp8`, `int8`; verified in the pin source) and `nvfp4`, `k8v4` from our patches (0001 and 0014);
- `BASALT_NVFP4_WRITER=legacy|f6|mse[+r128|+r16|+r0]` (0011) with the prompt-path fix (0012; without it `r0`/`r16` and `f6`/`mse` prompt rows were wrong);
- reader d1 (0006), selected with `BASALT_NVFP4_READER=d1`;
- 0010 (KV dump) is in it and inactive unless `BASALT_KV_DUMP` is set.
Not in it: patches 0007 to 0009 (readers d2, d3, X1), `patches-prefill/0201` (FP8 prompt attention; under k8v4 it has no effect anyway). `basalt-nvfp4kv-writerfix` has fp16, fp8, int8, nvfp4 and the writers but not k8v4. `basalt` (the pin) lacks nvfp4 and k8v4. Confirmed by reading `nix/k8v4.nix`, `flake.nix` line 48 and `patches/README.md`; the build was not run for this task (the earlier `basalt-k8v4-tests` build passed 94 of 94 CPU tests, `kv-k8v4.md`).
## 7. Open points and limits
- **Binary rows have never been run.** The row layout is read from `ppl_gate.hpp` and `score.py` in the pin. If the engine's stdio buffer flushes after `DONE`, `score_full` waits up to 30 s for the expected byte count and then fails with a clear error; if rows are `fwrite`n to a file that other requests also append to, the byte ranges stay valid (one request at a time).
- The engine row stores `lg - lse` in float32 with a float32 `lse`; the harness renormalises in float64, which removes the `lse` rounding but not the float32 rounding of the logits themselves. Read from the source, not tested.
- fp16 pool capacity and the effect of `--max-context` on the pool are unmeasured (section 4). The plan's preflight (step 1 of the run plan) logs the `KV pool` line per format.
- `--max-context depth + 5120` differs between depths but not between formats at a depth. Whether `--max-context` changes numerics is not checked; formats at one depth always share it.
- Prefill streams the same prompt through every format's prompt kernel; the fp16 prompt path is a different kernel family from the nvfp4/k8v4 one, so "fp16 vs X" includes the prompt-kernel difference for the first FIRST positions' KV as well as the teacher-forced tail. That is inherent in the format comparison.
- Three streams per depth: the bootstrap interval is coarse (section 5). More seeds (`--seeds 1,2,3,4,5,6`) cost 2.4 GiB x formats per depth and about 20 s to 160 s of engine time per extra stream and format.
- Determinism (fp16 vs fp16b, and an fp8 rerun if wanted) is a precondition, not an assumption: any nonzero value there is the noise floor for everything else.
- `legacy` on binary rows uses the engine's float32 row; the text path rounds to 6 decimals, so the two legacy values can differ in the 7th place.

## GPU result, 2026-11-28 (`results/2026-11-28-kld-truth/report.md`)
Build `basalt-k8v4`, `BASALT_NVFP4_READER=d1`, official pack. Exact full-vocabulary KL, 3 streams x 3,072 rows per depth, 95% two-stage bootstrap. fp16 vs fp16 rerun: exactly 0 at every depth (deterministic). Pool at `--max-context 1048576`: fp16 288,768, fp8 524,288, k8v4 616,038, nvfp4 747,110 positions.

Exact KL(P16 || P) (mean over streams):

| Depth | fp8 | k8v4 | nvfp4 f6 | nvfp4 f6+r0 | nvfp4 legacy |
|---:|---:|---:|---:|---:|---:|
| 32K | 0.00636 | 0.00557 | 0.00693 | 0.00729 | 0.00766 |
| 64K | 0.00576 | 0.00543 | 0.00781 | 0.00698 | 0.00889 |
| 128K | 0.00526 | 0.00522 | 0.00597 | 0.00612 | 0.00705 |
| 256K | 0.00593 | 0.00616 | 0.00796 | 0.00650 | 0.00733 |

Ratio to fp8 (target <= 1.10, upper 95% bound in brackets): k8v4 0.88 [1.03] / 0.94 [1.11] / 0.99 [1.11] / 1.04 [1.15]; nvfp4 f6 1.09 / 1.36 / 1.13 / 1.34; f6+r0 1.15 / 1.21 / 1.16 / 1.10; legacy 1.21 / 1.54 / 1.34 / 1.24.

Findings:
1. **FP8 KV itself costs as much as the compressed formats do relative to it.** KL(fp16 || fp8) is 0.0053 to 0.0064, about the same size as KL(fp8 || nvfp4). Most of the earlier "NVFP4 vs FP8 gap" is two errors of the same order, not FP8 being near-lossless.
2. k8v4 matches fp8 (point estimate at or below 1.04 at every depth; upper bound meets 1.10 at 32K only).
3. NVFP4 is 1.1 to 1.5x fp8. The `f6` writer helps at 32K and 128K, `f6+r0` at 256K; no single writer wins everywhere.
4. The old top-256 estimator and the exact KL agree within about 2% (legacy vs exact columns in the report), so earlier harness KLDs were not materially wrong.
