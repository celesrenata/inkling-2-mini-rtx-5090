# KV-cache format sweep (offline, CPU): which 10 KiB/position format beats NVFP4?

**Everything here is an offline proxy measured on one 32K dump with the CPU tool. Nothing ran on a GPU and no engine code changed.** The proxy ranks candidates for GPU work. It does not establish that any candidate passes the model-level gates (section 9).

Purpose: the outside review in `nvfp4-review-brief.md` argues that the 0.9% K NMSE of the shipped NVFP4 K writer is a property of the E2M1 representation, not of the 10 KiB/position budget. This sweep tests that on the same dump as `results/2026-11-28-nvfp4-writer/offline/report.md`: 175 stage-1 formats (including held-out variants) and 16 stage-2 K+V combinations at the same or similar byte budget, same attention model, same 63 queries.

Sources: tools `tools/nvfp4-accuracy/kv_sweep_quant.py` (formats, byte accounting) and `kv_sweep.py` (evaluator, report). Results: `results/2026-11-28-kv-sweep/report.md` and `report.csv`. Run log: `results/2026-11-28-kv-sweep/run.log`. Reproduction check: `results/2026-11-28-kv-sweep/repro-check.md`.

## 1. Top-5 ranking

Selection rule, written before reading the final table:

1. Eligible: shipped bytes/position <= 10,240 (the legacy NVFP4 budget, 8 visits x 8 kv heads), no recent-key ring, and neither median relative output error nor median KL worse than legacy.
2. Score = sqrt((KL / KL legacy) x (rel err / rel err legacy)), lower is better. Calibrated formats (`@cal-even`) are scored on the held-out (odd) queries; in-sample `@cal-all` rows are not eligible.
3. The list below is the best variant of each distinct design. Sibling group sizes of the same KIVI design are in the note under the table.

Values are medians over 63 queries x 24 query heads x 8 visits (source: `results/2026-11-28-kv-sweep/report.md`, "Summary"). "Held-out" is the median on the odd-indexed queries (see section 5).

| # | format | bytes/pos shipped | fixed bytes | rel err med | KL med | rel vs legacy | KL vs legacy | rel vs fp8 | KL vs fp8 | rel vs k8v4 | KL vs k8v4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `g128b5a/i4s16e|r0` (KIVI K, 128-token groups, 5-bit asym; V int4) | 9,984 | 2 MiB open buffer | 3.798e-02 | 2.503e-03 | 0.55x | 0.065x | 2.08x | 0.95x | 1.07x | 0.95x |
| 2 | `lm5/i4s16e|r128` (Lloyd-Max 5-bit K; V int4) | 10,240 | 512 B codebooks | 4.427e-02 | 6.294e-03 | 0.64x | 0.16x | 2.43x | 2.4x | 1.24x | 2.4x |
| 3 | `i5s16e/i4s16e|r128` (int5 per 16, E4M3 scale; V int4) | 10,240 | 0 | 4.550e-02 | 6.970e-03 | 0.65x | 0.18x | 2.49x | 2.6x | 1.28x | 2.6x |
| 4 | `mse+ctr/mse|r0` (NVFP4 rows, per-channel mean removed) | 10,240 | 16 KiB means | 4.850e-02 | 1.648e-02 | 0.70x | 0.43x | 2.66x | 6.2x | 1.36x | 6.2x |
| 5 | `mse+qw+gainq@cal-even/mse|r0` (NVFP4 rows, query-weighted scale search, per-row gain) | 10,240 | 0 (weights offline) | 4.910e-02 (held-out) | 1.839e-02 (held-out) | 0.71x | 0.48x | 2.7x | 6.9x | 1.38x | 6.9x |

References on the same dump (same report): legacy 10,240 B, rel 6.949e-02, KL 3.841e-02; mse 10,240 B, rel 5.714e-02, KL 2.453e-02; fp8 16,384 B, rel 1.825e-02, KL 2.647e-03; k8v4 (`fp8/legacy|r0`) 13,312 B, rel 3.559e-02, KL 2.647e-03.

Notes:
* "vs" columns are ratios of the medians (held-out for #5, using legacy's all-query median as the divisor). KL and rel are different quantities: rel includes V error, KL covers keys only (V does not enter the softmax).
* Candidates 1 to 3 pair their K format with V int4 (`i4s16e`, V NMSE 1.058e-02, worse than NVFP4 V at 8.70e-03). Their rel err floor is set by V. Pairing with V f6 lowers rel err further but costs 512 B/pos extra in the shipped layout (see report rows `*/f6`).
* KIVI siblings of #1, same rule: `g32b5s/i4s16e|r0` 10,240 B, rel 4.001e-02, KL 3.799e-03; `g64b5s/i4s16e|r0` 9,984 B, rel 4.079e-02, KL 4.531e-03; `g128b5s/i4s16e|r0` 9,856 B, rel 4.129e-02, KL 5.048e-03. The shortlist for stage 2 came from stage 1: the four K-only KIVI formats with K <= 88 B/pos/head and the lowest KL (`g128b5a`, `g32b5s`, `g64b5s`, `g128b5s`, all `r0`; KL x K-bytes ordering gives the same four).
* Outside the byte budget, by design: `mse/mse|r128+rec1024f8kv` (fp8 mirror of the 1024 most recent K and V) gives rel 3.407e-02, KL 1.376e-02 at 10,240 B + a 16 MiB ring (512 B/pos at 32K, 64 B/pos at 256K). `mse/mse|r128+rec4096f8` (K only mirrored) gives rel 3.960e-02, KL 7.828e-03 with a 32 MiB ring. They do not rank because the ring is extra memory.
* Formats with more bits are better but not in budget: for example `i6a32h/f6|r128` reaches rel 3.061e-02, KL 1.257e-03 at 12,288 B (+20%).
* #4 and #5 are NVFP4-compatible rows (codes and scales unchanged, 8 B pad used or not). #4 needs the per-visit means to exist before keys are written, which is a writer-design problem (section 8).

## 2. Format grammar and byte accounting

Name: `<kspec>/<vspec>|<rot>` plus optional `+rec<N>f8|f16[kv]`. Sources: `kv_sweep_quant.py` docstring and `--list`.

| spec | meaning | K or V bytes per kv head per position (exact) |
|---|---|---|
| `legacy`, `mse`, `f6` | NVFP4: E2M1 codes, E4M3 scale per 16 (writer variants) | 64 + 8 = 72; shipped 80 (8 B pad) |
| `fp8` | E4M3 per element | 128 |
| `fp16` | dump precision | 256 |
| `i<b><s\|a><16\|32><e\|h>` | integer, b bits, symmetric or asymmetric (scale + offset), block 16 or 32, metadata E4M3 (`e`) or fp16 (`h`) | e.g. `i5s16e` 80 + 8 = 88; `i5a16e` 80 + 16 = 96; `i6s16e` 96 + 8 = 104 |
| `fp6e3m2`, `fp6e2m3` | 6-bit float, E4M3 scale per 16 | 96 + 8 = 104 |
| `lm4/5/6` | Lloyd-Max codebook on block-normalised values, E4M3 scale per 16, one codebook per visit shared over heads | like int with the same bits; codebook 2^bits x 2 B per visit |
| `g<G>b<b><s\|a>` | KIVI: per-channel scale (and offset) per G-token group, K only | `g128b5a`: 80 + 4 = 84; `g32b5s`: 80 + 8 = 88 |
| `+gain`, `+gainq`, `+vgain` | per-row fp16 gain stored in the pad | +2 B taken from the 8 B pad (row 74, shipped 80) |
| `+ctr` | per-visit per-head per-channel mean removed, restored after dequant | 2,048 B per visit (8 heads x 128 x fp16) |
| `+qw` | scale search weighted by the query second moment (base `mse` only) | 0 stored |
| `|r128`, `|r0` | K rotated by the 128-point WHT (Q rotated identically at logits time) or not; V is never rotated | 0 |
| `+rec<N>f8\|f16[kv]` | mirror of the N most recent keys (and values with `kv`) in fp8 or fp16 | ring N x 128 x width per kv head per visit |

Bytes/position in the report are summed over 8 kv heads x 8 visits (64 head-visits): legacy = (72 + 72) x 64 = 9,216 exact, (80 + 80) x 64 = 10,240 shipped. The int5 and int4 formats fit the shipped total (`i5s16e/i4s16e` 88 + 72 = 160 B = the legacy 160 B), so they use the pad bytes. `kv_sweep_quant.py --list` prints name, K bytes, V bytes, `meta_fits_8B`, fixed bytes per visit and open-buffer bytes for all 156 base names. Any format with `meta_fits_8B = False` (asym metadata 16 B, every KIVI) needs metadata outside the 8 B pad.

## 3. RoPE evidence

Inkling's main model has no RoPE, so cached keys carry no position-dependent rotation and per-channel key statistics are stationary over tokens. That is what makes per-channel schemes (KIVI groups, centering, per-channel mean) usable on stored keys without an inverse rotation.
* `docs/model-contract.md` line 42: "relative bias, no RoPE" (HF `text_config` has no `rope_theta`; no rope key in Basalt geometry `src/models/inkling2/pack.hpp:20-34`).
* `docs/model-contract.md` line 107, item 5, RESOLVED: no rotary or `inv_freq` tensor in the index; `rope_theta` 1e6 only in `mtp_config`; `rope`/`rotary` appear only in the drafter code (`dspark.cpp`, `dflash2.cpp`) and the converter's drafter keys.
* Basalt kernels (checked in the context file of this task, `/tmp/inkling-up/basalt/src/models/inkling2/kernels/prep.cuh` and `attn.cu`): no rope; rope only in `dspark.cu` and `dflash2.cu`.
The main-model position information is the relative bias `r . table[:, p-j]` for `p-j < extent`, which the evaluator models (section 4). The 128-point WHT rotation (`r128`) is a quantization device applied by the writer and undone by rotating Q, not a position encoding.

## 4. Attention model used for scoring

Same as `nvfp4_eval.py` (cross-checked to 1e-5 in `kv_sweep.py --selftest`): for query head h (kv head h//3) at sampled position p, `logit_j = q.k_j / sqrt(128) + (p-j < extent ? r.table[:, p-j] : 0)` for keys j <= p; softmax over the keys and a per-head sink logit (the sink enters only the denominator); `o = sum_j p_j v_j`. The relative bias and the sink are modelled. The output gate (a per-element sigmoid, equal for reference and test output) is omitted. Reference is the fp16 dump.

Why centering must restore the mean: the sink breaks shift invariance. `softmax(L + c)` over keys alone does not change, but with a finite sink logit it does, because the sink competes with keys on the absolute scale. A key transform that moves every logit by a constant (centering) must add the constant back exactly: `+ctr` computes `dq(k - mu) + mu` and a selftest ("sink matters") shows the failure mode of not doing so. In an engine this is one `q.mu` scalar added to each logit of a query head.

Metrics per (sampled query, query head): relative output error `||o - o_ref|| / ||o_ref||`, KL(p_ref || p) over keys + sink, mean absolute logit error, and region substitutions (first 64 keys, near keys, rest; fp16 elsewhere). K NMSE is measured in the stored (rotated) domain, V NMSE directly.

## 5. Held-out split and cross-fit codebooks

Calibrated formats (`+qw`, `+gainq`) use the query second moment in the stored domain. `@cal-all` calibrates on all 63 queries and is **in-sample** (it scores the same queries it was fitted on); `@cal-even` calibrates on the even-indexed queries and its held-out score is the median over the odd-indexed queries. The report's "held-out" columns score every format on the odd queries, so baselines are scored on the same set. The held-out numbers are the ones quoted here. For example `mse+qw+gainq@cal-all/mse|r0` shows rel 4.843e-02, KL 1.801e-02 on the odd queries against 4.910e-02, 1.839e-02 for `@cal-even`: in-sample is about 1.4% optimistic in rel and 2% in KL.

Lloyd-Max codebooks (`lm4/5/6`) are fitted per visit on up to 4,096 sampled rows per position parity (2M value cap) and cross-fit by position parity: rows at even positions are quantized with the codebook fitted on odd positions and vice versa. The centering mean is the fp16-rounded mean of the rotated keys of the visit, taken over the whole 32K sequence (an offline statistic, not available online).

Neither split removes the shared-prompt limit: all queries and all keys come from one coding prompt (section 9).

## 6. Headline tables

Source for all numbers in this section: `results/2026-11-28-kv-sweep/report.md`. Medians over queries x heads x visits. Reproduction check against `results/2026-11-28-nvfp4-writer/offline/report.md`: the legacy, mse, f6, fp8 and k8v4 rows match to every printed digit (section 7).

| format | B/pos shipped | K NMSE | V NMSE | rel med | rel p95 | KL med | KL p95 |
|---|---|---|---|---|---|---|---|
| legacy | 10,240 | 9.053e-03 | 8.697e-03 | 6.949e-02 | 2.040e-01 | 3.841e-02 | 1.134e-01 |
| mse | 10,240 | 6.614e-03 | 6.680e-03 | 5.714e-02 | 1.637e-01 | 2.453e-02 | 7.259e-02 |
| f6 | 10,240 | 7.562e-03 | 7.519e-03 | 6.210e-02 | 1.810e-01 | 3.041e-02 | 8.970e-02 |
| fp8 | 16,384 | 7.034e-04 | 7.029e-04 | 1.825e-02 | 5.284e-02 | 2.647e-03 | 8.097e-03 |
| k8v4 (`fp8/legacy|r0`) | 13,312 | 7.034e-04 | 8.697e-03 | 3.559e-02 | 8.838e-02 | 2.647e-03 | 8.097e-03 |
| #1 `g128b5a/i4s16e|r0` | 9,984 | 1.072e-03 | 1.058e-02 | 3.798e-02 | 9.839e-02 | 2.503e-03 | 6.317e-03 |
| #2 `lm5/i4s16e|r128` | 10,240 | 1.591e-03 | 1.058e-02 | 4.427e-02 | 1.114e-01 | 6.294e-03 | 1.841e-02 |
| #3 `i5s16e/i4s16e|r128` | 10,240 | 1.841e-03 | 1.058e-02 | 4.550e-02 | 1.144e-01 | 6.970e-03 | 2.041e-02 |
| #4 `mse+ctr/mse|r0` | 10,240 | 5.120e-03 | 6.680e-03 | 4.850e-02 | 1.366e-01 | 1.648e-02 | 4.051e-02 |
| #5 `mse+qw+gainq@cal-even/mse|r0` | 10,240 | 7.028e-03 | 6.680e-03 | 4.978e-02 (all) | 1.381e-01 | 1.798e-02 (all) | 4.307e-02 |

Region breakdown (median rel err, oracle substitution: the format is applied only to keys and values in the region):

| format | first 64 keys | near keys | rest |
|---|---|---|---|
| legacy | 1.002e-03 | 3.266e-02 | 2.315e-02 |
| fp8 | 2.572e-04 | 8.557e-03 | 5.887e-03 |
| k8v4 | 4.762e-04 | 1.682e-02 | 1.159e-02 |
| #1 | 5.784e-04 | 1.842e-02 | 1.391e-02 |
| #2 | 6.473e-04 | 2.140e-02 | 1.596e-02 |
| #3 | 6.692e-04 | 2.227e-02 | 1.601e-02 |
| #4 | 7.125e-04 | 2.368e-02 | 1.664e-02 |
| #5 | 7.396e-04 | 2.484e-02 | 1.810e-02 |

Reading: error is concentrated in near keys (the relative bias keeps their weights high) and in the "rest"; the first 64 keys contribute little. This is why the recent-key mirror helps rel err most (`rec1024f8kv`: near-key rel 9.482e-03) and why K-only formats at KL 2.5e-3 still sit at rel 3.8e-2: the V int4 term.

## 7. Pareto and mixed precision

Pareto fronts from `report.md` ("Pareto-optimal formats"), over all 175 stage-1 formats and the 16 stage-2 formats. R = best median rel err for its bytes, K = best median KL.

| format | B/pos shipped | rel med | KL med | front |
|---|---|---|---|---|
| `lm5/i3s16e|r128` | 9,216 | 8.419e-02 | 6.294e-03 | rel, KL |
| `g128b5a/i4s16e|r0` | 9,984 | 3.798e-02 | 2.503e-03 | rel |
| `g128b5s/i4s16e|r0` | 9,856 | 4.129e-02 | 5.048e-03 | rel |
| `mse/mse|r128+rec1024f8kv` | 10,240 (+ring) | 3.407e-02 | 1.376e-02 | rel |
| `i6s16e/i3s16e|r128` | 10,240 | 8.088e-02 | 1.639e-03 | KL |
| `g128b5a/f6|r0` | 10,496 | 3.229e-02 | 2.503e-03 | rel |
| `i6s16e/f6|r128` | 11,776 | 3.170e-02 | 1.639e-03 | rel |
| `i6a32h/f6|r128` | 12,288 | 3.061e-02 | 1.257e-03 | rel |
| `fp8/fp8|r0` | 16,384 | 1.825e-02 | 2.647e-03 | rel |
| `g128b6a/fp16|r0` (K only, V fp16) | 22,784 | 5.582e-03 | 5.980e-04 | rel, KL |

(The exact complete lists, including stage-1 rows with V3 that win KL because V does not enter KL, are in `report.md`; rows `*/i3s16e` have rel err above legacy and are not candidates.) The grid shows the K-only KL gain is cheap (int5 per-row scale cuts KL 5.5x vs legacy at the same bytes), while rel err is then limited by V (NVFP4 V NMSE 8.7e-03, int4 V 1.06e-02).

Mixed precision per visit (`report.md`, "Mixed precision per visit"; base `legacy/legacy|r128`, promoted visits use fp8 K and keep V NVFP4). Evaluated per visit independently and summed, so it is a proxy (section 9). Promoting a single visit to fp8 K costs +384 B/pos shipped and changes the visit's median rel err by -1.46e-02 (visit 0, the smallest gain) to -5.05e-02 (visit 7, the largest) and KL by -1.54e-02 (visit 0) to -4.77e-02 (visit 1). Visit 7 is the largest rel err contributor in every format (legacy rel 1.176e-01 in the per-visit table vs about 7e-02 for visits 1 to 6). The front over all 256 assignments goes from `nnnnnnnn` (10,240 B, sum rel 5.78e-01, sum KL 3.13e-01) to `FFFFFFFF` (13,312 B, sum rel 2.99e-01, sum KL 2.16e-02); `nFnFnFnF` (11,776 B) already gives sum rel 4.14e-01 and `nFFFFFFF` (12,928 B) sum KL 3.7e-02. Mixed-visit schemes are therefore a way to spend the 10 KiB to 13 KiB range, and are dominated at equal bytes by candidates 1 to 3 on KL (e.g. `nFnFnFnF` at 11,776 B has summed KL 0.156, mean 0.0195 per visit; `i6s16e/f6|r128` at 11,776 B has median KL 1.64e-03).

## 8. Expected GPU cost per candidate (hypotheses, nothing measured)

All figures below are design estimates from the layouts; none has been run. The current NVFP4 reader path unpacks 4-bit E2M1 codes through a conversion, one E4M3 scale per 16 elements, in rows of 80 B (16-byte aligned).

| # | row layout and alignment | unpack work per element | extra metadata fetches | Q rotated like K? | writer cost |
|---|---|---|---|---|---|
| 1 `g128b5a/i4s16e|r0` | K code row 80 B (16-byte aligned) + 4 B/pos of per-channel scale/offset in a separate per-group store; V int4 row 72 B (8-byte aligned) | 5-bit unpack (8 codes per 5 B, shift/mask, about 2 to 3 integer ops per element) + 1 FMA with per-channel scale/offset; V 4-bit | per-channel scale+offset vector per 128-token group (128 x 2 x fp16 = 512 B/group) per kv head, loaded once per key tile; plus choice between fp16 open-group buffer and quantized store per key | no (`r0`; Q unrotated) | highest: tokens accumulate in an fp16 open buffer (128 x 256 B per kv head per visit, 2 MiB for 64 head-visits); at group seal the writer computes per-channel min/max over 128 tokens and writes codes; a seal kernel on every 128th token; the engine must also handle partial groups in prefill and speculative windows |
| 2 `lm5/i4s16e|r128` | K row 88 B (8-byte aligned, not 16), V row 72 B | 5-bit unpack + 32-entry fp16 codebook lookup from shared memory (bank conflicts possible) + 1 multiply by block scale; V 4-bit | 1 B scale per 16 inside the row; codebook per visit (64 B) once per kernel | yes (same WHT as `r128` today) | moderate: nearest-codeword search over 32 levels per element on the writer, and codebooks must be fitted offline or from the prefill (per visit, shared over heads) |
| 3 `i5s16e/i4s16e|r128` | K row 88 B (8-byte aligned), V row 72 B | 5-bit unpack + int-to-float + 1 multiply by block scale (about 3 to 4 ops per element) | scales inline in the row | yes | low: absmax/scale rounding per block, the same shape as the current writer |
| 4 `mse+ctr/mse|r0` | unchanged NVFP4 rows (72 B + 8 B pad, 16-byte aligned) | unchanged (4-bit E2M1 + E4M3 scale) | one `q.mu` per query head per visit (128 fp16 per kv head, 2 KiB per visit), added to every logit | no (`r0`; the shipped writer modes `legacy+r0` exist, see `nvfp4-accuracy.md`) | low in the kernel (subtract mu, then the existing mse search) but the means must be known before keys are written: an online running mean makes `dq(k - mu) + mu` inconsistent between earlier and later tokens unless mu is frozen after the prompt |
| 5 `mse+qw+gainq@cal-even/mse|r0` | NVFP4 rows with a 2 B fp16 gain in the pad (row 74 B, shipped 80) | unchanged + 1 multiply by the row gain (can be folded into the logit) | none | no | highest of the NVFP4-compatible ones: query-weighted scale search needs per-visit weights `w` [8, 128] (the query second moment) calibrated offline, and the gain is a per-row least-squares fit |

Common to all: the cost of a format is decided by the decode kernel at 256K depth (K and V reads dominate), not by arithmetic count. Formats with 88 B rows break the 16-byte vector load of the current 80 B row and need 8-byte loads or a different row stride (96 B would restore alignment at +9% bytes). Table access time (#2) and the group-boundary logic (#1) are the two items most likely to cost real time. These are risks to test in the run plan, not results.

## 9. What the offline proxy cannot show

Required reading before quoting any number above.

* **No downstream propagation.** Each of the 8 visits is evaluated independently on the fp16 dump of that visit. The K and V that later visits see are the fp16 ones, so quantization error does not travel through the attention-residual mixing or through the 3x core loop, where it can compound or be corrected. Per-visit errors are summed only in the mixed-precision proxy, which is additive by construction.
* **No output gate.** The per-element sigmoid gate is omitted for both reference and test output.
* **Small, single-prompt sample.** 63 sampled query positions (positions spaced 508 apart from 1024) on one coding prompt at 32K; 24 query heads. The held-out split divides these 63 queries, not different prompts. Calibrated and codebook formats are fitted on the same prompt (cross-fit by position parity or by query parity), which does not test transfer to other text.
* **Context length.** tau (the depth-scaled attention temperature factor) is at its 32K value (1.139) and not at 256K (about 1.35), values taken from the external review's table. In that review's analysis the logit error variance scales with tau squared (about 1.8x between 8K and 256K), and softmax sharpness changes with context. Ordering of candidates may change at 256K; the sweep cannot say.
* **The dump is fp16.** The reference is the fp16-rounded K, V and Q, so the reference itself carries fp16 rounding error. Format differences smaller than fp16 rounding (the `fp16` floor of about 1e-6 relative in the centering selftest) are not meaningful.
* **Metrics are proxies.** rel err and KL measure the output of one attention operation with a fixed fp16 Q; they do not measure final-model KLD, top-1 agreement or task accuracy. NVFP4 to fp8 ordering is consistent with the GPU measurements (fp8 better), but the magnitudes (rel err 3.8x, KL 14x between fp8 and legacy here) are not the GPU KLD ratios (0.00431 vs 0.00665 on wikitext, `kv-precision.md`).
* **In-sample calibration.** `@cal-all` rows, and the global centering mean in `+ctr` (fitted on the full 32K sequence), are optimistic. Quote held-out values and treat `+ctr` as an upper bound on an online implementation.
* **Final-model KLD and the task gates need the GPU.** The pass gates used so far (KLD <= 0.0100 to 256K, top-1 >= 95%, composite lower bound >= -5 pp) are in `docs/kv-format-sweep-run-plan.md`. No candidate here has been tested against them. The ranking is a pre-filter for those runs, not evidence that a candidate would pass.

## 10. Conclusion within the limits

Within this proxy, at the same shipped 10,240 B/position, K formats other than E2M1 (int5 with per-16 scales, Lloyd-Max 5-bit, KIVI per-channel groups) cut median key-side KL by 5x to 15x against legacy NVFP4 (KL 3.841e-02 to 2.5e-03 to 7.0e-03), and K NMSE from 9.05e-03 to 1.1e-03 to 1.8e-03. This supports the review's reading that the NVFP4 error is a property of the E2M1 representation rather than of the 10 KiB budget. It does not show that the model-level accuracy follows: the output error (rel) improves less (0.55x to 0.65x of legacy) because V int4 is worse than NVFP4 V on NMSE, and propagation effects are not modelled. Candidates 1 to 3 trade a K-side gain for a V-side loss; V formats at the same bytes are the open item (`+vgain` did not help in this sweep and `i3s16e` V is worse than legacy).
