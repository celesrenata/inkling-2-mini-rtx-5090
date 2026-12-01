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
