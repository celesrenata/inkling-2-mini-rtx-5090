# RATFIRE Viper V6: pre-registered gates for the X1 reader (written before any model measurement)

Date 2026-11-30, before the first KLD run of `BASALT_ATTN_D_X1=1`. Candidate under test: patch 0066 (two E2M1 query terms,
`mma.kind::mxf4nvf4`, keys unchanged) on the pool engine plus Viper patches (`basalt-ratfire-viper`). Reference: the A-f6
target as deployed (`--kv nvfp4`, `BASALT_NVFP4_WRITER=f6`, d1 reader, 80 B rows). X1 only runs in decode attention at 32,768 keys
or more (below that `attention_decode` uses other readers), so quality is measured with decode scoring at depth, not the
short wikitext screen.

Measurement: `kld-matrix` (docs/kld-ground-truth.md): exact full-vocabulary KL on whole rows, one engine, one pack
(`ratfire2-A-f6-allnvfp4-dspark.basalt`), identical token streams, three formats: `fp16` (KV), `nvfp4-f6` (reference), `nvfp4-f6x1`
(candidate: same plus `BASALT_ATTN_D_X1=1`). Depths 32K, 64K, 128K, seed 1 first.

Gates (all per depth, pooled exact mean over the stream's rows; X1 passes only if every gate passes at every depth):
- **G-X1a (direct):** KL(f6 || f6x1) <= 0.05 x KL(fp16 || f6). The query change may move the output distribution by no more than
  5% of what the cache format already costs. (Offline estimate: about 0.5%.)
- **G-X1b (total):** KL(fp16 || f6x1) <= 1.05 x KL(fp16 || f6).
- **G-X1c (top-1):** the argmax of f6x1 equals the argmax of f6 on at least 99.5% of rows.
- A launch-to-launch determinism check is the fp16 / fp16b pair of the matrix if run; a nonzero value would set the noise floor
  for G-X1a (X1 and f6 are separate launches).
Then, only if all pass: speculative acceptance and committed tokens a window on the private port (paired, 5-12% noise),
coding and retrieval (the existing code-edit set), batch composition, checkpoint/park/rollback; none of these is run yet.
Failing any gate closes X1 as a quality candidate; the kernel stays an opt-in research reader.

## Result (2026-12-01): X1 fails G-X1a and G-X1b. Closed as a quality candidate.
Engine `basalt-ratfire-viper` (pool + 0058-0067), pack `ratfire2-A-f6-allnvfp4-dspark.basalt`, seed 1, one stream of 3,072 scored
rows per depth and format, exact full-vocabulary KL, production stopped for the runs and restored. Raw: `results/ratfire5/v6-kld/`
(two run directories; the first stopped at 32K on a missing rows file because of `--cleanup`, the second reran without it).
One stream and one seed: no confidence interval, and the pre-registered gates were evaluated on point estimates only.

| depth | KL(fp16 ‖ f6) | KL(fp16 ‖ f6+X1) | KL(f6 ‖ f6+X1) | G-X1a limit (0.05 x KL(fp16‖f6)) | G-X1b limit (1.05 x) |
|---|---|---|---|---|---|
| 32K | 0.006977 | 0.006482 | **0.003671** | 0.00035 | 0.00733 |
| 64K | 0.006078 | 0.007514 | **0.004809** | 0.00030 | 0.00638 |
| 128K | 0.005322 | 0.005785 | **0.004228** | 0.00027 | 0.00559 |

- G-X1a fails by a factor of 10-16 at every depth (the direct KL between f6 and f6+X1 is 53-79% of the cache's own KL, not 0.5%).
- G-X1b fails at 64K (0.00751 > 0.00638) and 128K (0.00579 > 0.00559); the 32K total is below f6, which is within what one stream can show by chance.
- f6 against a second f6 launch is exactly 0.000000 at 64K and 128K, so launch noise is zero and the differences are real.
- Query terms barely matter at the model level (64K, KL(f6 ‖ X)): one term 0.006456, two terms 0.004809, three terms 0.004090. The
  offline study predicted 1.1e-2, 9.5e-5 and 1.3e-6 for the same three. The model-level floor of about 0.004 is therefore
  not query quantisation.
- The kernel parity test says the same: three terms still give max_rel 0.0024 against the CPU reference (d1: 0.0007;
  two terms: 0.005). Something in the mxf4nvf4 QK path adds error that more query terms do not remove. Candidates, not tested:
  reduced-precision accumulation inside the FP4 tensor-core MMA, the E4M3 scale product, or the way the 16-key scale bytes map
  to k blocks. G-X1c (top-1) was not computed since the primary gates already fail.
Consequence: X1 is not a quality candidate in this form. The speed measured for it (-4..-16% alone) is not usable until the
residual is explained. Next, if X1 is pursued: a micro-test of one `m16n8k64` against an fp32 dot product on real K to find where
the 0.0024 comes from (V3's E0M3 question depends on the same accumulation behaviour). The SoA layout is unaffected: it is
bit-identical.

## Accumulation micro-test (2026-12-01): the FP4 MMA is exact; the model-level residual is not in the QK arithmetic
Tools: `tools/viper/mma_acc_gen.py` (real operands from the 32K dump, visit 2: 64 random tiles of 16 rotated query rows x 8
stored f6 keys, two k64 steps), `mma_acc.cu` (the kernel's exact fragment layout, sm_120a, nvcc 13.3.73, RTX 5090 driver
620.70.06), `mma_q.cu` (the kernel's own query quantisation copied verbatim, T terms). Production stayed up (tiny kernels).
1. **MMA vs exact dot of the dequantised operands** (`mma_acc`): step 0 alone, step 1 alone and both steps into one accumulator
   all give max abs error **0.0** over 64 x 128 outputs (values up to 217): the products and sums are exact in fp32, so
   mxf4nvf4 does no lossy accumulation here, and the fragment and scale layout of patch 0066 is right.
2. **Kernel query quantisation vs the true fp32 query** (`mma_q`, dot over k=128 against the dequantised stored keys, pre-scale
   units where |logit| rms is 40.7): relative rms error 1 term 8.9e-2, 2 terms 7.9e-3, 3 terms 8.1e-4, 4 terms 7.9e-4. After
   the 0.0884 attention scale, 3 terms give a mean absolute logit error of 0.0023, the same as the offline study (0.0021).
   The floor from 3 terms on is the E4M3 block-scale underflow of the third residual (scale = amax/6 below 2^-9). So the
   kernel and the offline model agree, and the offline model predicts a KL of about 1e-6 for 3 terms.
So neither the MMA nor the query quantisation explains KL(f6 || f6+X1) = 0.004 (and its near independence of the term count:
0.0065, 0.0048, 0.0041 for 1, 2, 3 terms; the micro-test says the logit error falls 10x per term, so KL should fall 100x).
The cause is somewhere else in how the reader runs inside the model: a path or data class that the parity harness and the
offline study do not cover. Not found by reading the kernel. Candidates, none tested: a launch path that X1 now takes that d1 did
not (shallow-depth splits, window layers if any carry NVFP4 rings, multi-row scoring windows), a cache state the random parity
data does not produce, or an interaction with the zero-filled invalid cells.
Next, to find it: an in-engine comparison mode (`BASALT_ATTN_D_X1=cmp`: run d1 and X1 on the same inputs, write the
difference statistics per launch class: key count, rows, window or full), then read which class the difference lives in.
X1 stays closed as a quality candidate until that is understood; the speed numbers are not valid until then.

## Explanation (2026-12-01): a rounding-chaos floor of KL ~0.004 between any two numerically different runs; G-X1a was ill-posed
Patches 0068-0070. Three experiments at 64K, same stream, same engine, production stopped for the runs and restored.
1. **Compare mode** (`BASALT_ATTN_D_X1=cmp|cmp3`, d1 output flows, X1 runs beside it, slice outputs o = acc / l compared in-engine).
   Every launch in the scored decode is full-attention, 1 row, first-row depth 32K-64K (no other launch class occurs). Per full
   layer (5, 11, ..., 47) and head the 2-term X1 differs from d1 by a mean 0.5-1.3% of the slice output (mean |dm| 0.02-0.03 in
   log2 units; worst cells layer 47 heads 19/20/5, mean 2.4%; no outlier layer or head). 3 terms: mean 0.06-0.15%, mean |dm|
   0.003 (10x smaller, as the micro-test predicts). `results/ratfire5/v6-kld/2026-12-01-b/engine-nvfp4-f6cmp*.log`.
   KL(f6 || f6cmp) = 0.000000: with d1's output flowing the run is identical to f6, so the plumbing is clean.
2. **Same KL, ten times smaller error.** KL(f6 || X1) with X1's output flowing: 1 term 0.0065, 2 terms 0.0048, 3 terms 0.0041.
3. **Noise control** (`BASALT_ATTN_D_NOISE=eps`: d1's scores x (1 + eps * hash noise in [-1, 1)), not X1 at all):

| run (64K, seed 1) | KL(f6 ‖ run) | KL(fp16 ‖ run) |
|---|---|---|
| f6 (reference) | | 0.006078 |
| score noise 1e-4 | 0.003736 | 0.006338 |
| score noise 1e-3 | 0.004163 | 0.007402 |
| score noise 1e-2 | 0.003896 | 0.006416 |
| X1 two terms | 0.004809 | 0.007514 |
| X1 three terms | 0.004090 | not run |

   A perturbation of 1e-4 relative on the scores gives the same KL(f6 ‖ run) as X1 (0.0037-0.0042 vs 0.0041-0.0048).
   Mechanism (inferred, not isolated): the scored tokens are generated, so their K/V are written through the NVFP4 quantiser; any
   change in the hidden state, however small, flips some E2M1 and scale-search decisions (and the Q8/FP8 activations), and the
   run then carries a different draw of quantisation noise. f6 against a second f6 launch is exactly 0, so this is not
   nondeterminism: it is sensitivity to any numeric change.
Consequences:
- **G-X1a was ill-posed.** "KL between f6 and the candidate <= 5% of the cache's own KL" cannot be met by any numerically different
  reader, including an arbitrarily accurate one (the 1e-4 noise run, 0.0037). The gate stays recorded as failed, because it
  was registered, but its failure says nothing about X1's accuracy. Any future gate of that form is invalid.
- **G-X1b needs more than one stream.** KL(fp16 || X1) = 0.00751 against f6's 0.00608 is +24% on this stream, but the noise
  runs themselves span 0.0063-0.0074 (+4% to +22%). X1 sits inside the spread of meaningless perturbations. One stream cannot
  resolve a 5% margin; the measured excess is not evidence that X1 is worse, nor that it is equal.
- The offline study's accuracy ranking (2 terms: 0.5% of the cache's KL) is not contradicted, because the model-level
  measurement could not see it through the floor.
- **This floor also applies to every other Viper candidate** and to batch-composition or reader changes in general: a
  "KL vs the current reader" criterion is unusable; only distance to fp16 over several streams and seeds is.
Status: X1 stays unadopted, now because it has not passed any valid test, not because it failed one. To qualify it (or any
numerics-changing reader): pre-register a new gate on KL(fp16 || candidate) minus KL(fp16 || f6) with a bootstrap interval over
at least 3 seeds x 3 depths, compared with a noise-control candidate (BASALT_ATTN_D_NOISE=1e-3) run on the same streams; X1 must be
statistically indistinguishable from the control and not above +5% of f6. That is about 1.5 h of engine time per candidate.

## Gate v2 for X1 (registered 2026-12-01 before any run of it; replaces G-X1a and G-X1b, which stay recorded as written)
Window: 30 minutes of production downtime, hard stop. Depth 64K, seeds 1, 2, 3 (three independent 3,072-row streams), labels
`fp16`, `nvfp4-f6` (reference), `nvfp4-f6x1` (X1, two terms), and two noise controls `nvfp4-f6n3` (score noise 1e-3) and
`nvfp4-f6n2` (1e-2), all on `basalt-ratfire-viper`, pack A-f6, `BASALT_NVFP4_READER=d1`. Pairs: fp16 against each of the other four.
Quantity per stream s and candidate c: D(c, s) = KL(fp16 || c) - KL(fp16 || f6) on stream s (paired by stream), and the relative form
D / KL(fp16 || f6) averaged over the three streams.
- **G-V1 (excess over f6):** mean relative D of X1 <= +5%.
- **G-V2 (against noise, decides the reading of G-V1):** compare X1's mean relative D with the two controls'. X1 is
  "indistinguishable from perturbation noise" if it lies within the range spanned by the controls' per-stream values (min to max over
  both controls and all three streams); "worse than noise" if its mean exceeds the largest control mean by more than the
  per-stream standard deviation of the control values.
- **Verdict table:** G-V1 passes -> X1 meets the quality target at this depth and seed count. G-V1 fails and G-V2 says
  indistinguishable -> "inconclusive: the test cannot separate X1 from noise at n = 3" (not a pass, not a failure of the reader).
  G-V1 fails and G-V2 says worse than noise -> X1 is rejected.
Limits stated in advance: n = 3 streams of one depth, one noise realisation per control level, no bootstrap interval (too few
streams), so a G-V1 pass would still need a longer run before adoption; the window cannot cover 32K or 128K.
If the window ends before all streams exist, only the pairs that completed are reported and the verdict is "incomplete".

## Gate v2 result (2026-12-01, 03:05-03:17 PST, 11 minutes of production downtime, restored)
Raw: `results/ratfire5/v6-gate2/` (run.log, pairs, engine logs). Depth 64K, seeds 1-3, exact full-vocabulary KL, 3,072 rows a stream.

| KL(fp16 ‖ run) | seed 1 | seed 2 | seed 3 | mean | relative to f6, per seed | mean relative |
|---|---|---|---|---|---|---|
| f6 (reference) | 0.006078 | 0.007295 | 0.009895 | 0.00776 | | |
| X1, two terms | 0.007514 | 0.007256 | 0.008190 | 0.00765 | +23.6%, -0.5%, -17.2% | **+2.0%** |
| noise 1e-3 | 0.007402 | 0.007225 | 0.008687 | 0.00777 | +21.8%, -1.0%, -12.2% | +2.9% |
| noise 1e-2 | 0.006416 | 0.007937 | 0.008425 | 0.00759 | +5.6%, +8.8%, -14.9% | -0.2% |

- **G-V1 (X1 mean relative D <= +5%): pass** (+2.0%).
- **G-V2: X1 is inside the control range** (-14.9% to +21.8%) and below the larger control mean plus a standard deviation
  (2.9% + 13.7%): indistinguishable from perturbation noise.
- Registered verdict: G-V1 passes, so X1 meets the quality target at this depth and seed count.
Caveat that decides how much this is worth (the gate registered it as a limit, the numbers now show its size): the per-stream
relative D of a meaningless perturbation spreads over -15% to +22% (sd 13.7%), so the mean of three streams carries a standard
error near 8%. A true +5% or +10% excess would not have been detected. The pass says X1 shows no excess larger than that
noise at 64K; it does not show X1 is within 5% of f6. Streams 1 and 3 also differ by 60% in f6's own KL (0.0061 vs 0.0099), so
the stream is the dominant effect and pairing removes only part of it. Resolving a 5% margin needs roughly 10-20 times the
streams (about 30-60 stream-launches a depth; hours), which is a different decision from this window.
Not run for X1 (all remain required before any adoption, per V6): 32K and 128K, speculative acceptance and committed tokens a
window, coding and retrieval gates, batch-composition sensitivity, checkpoint restore, and a paired end-to-end throughput A/B.
The kernel speed-up (-4% to -16%, 2-6% of a window) is smaller than the 5-12% run-to-run spread of end-to-end tok/s, so the
end-to-end A/B would not resolve it either without a long campaign.
