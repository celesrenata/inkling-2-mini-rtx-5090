# NVFP4 KV accuracy: code facts and offline evaluation

Goal: raise the accuracy of the NVFP4 KV cache (flake attr `basalt-nvfp4kv-d1`, patches 0001 to 0006) without changing the
byte layout the readers decode. This file is filled in stages. `Code facts` is read from source. The other sections are
placeholders that FEAT-003 fills from the offline tool's output.

Tags: **verified** = read from the patched tree this session; **estimate** = derived, not measured. All file:line cites are in
the patched tree (pin 6035661e + patches 0001..0006), paths relative to the Basalt source root, `kernels/` meaning
`src/models/inkling2/kernels/`. No GPU was used for anything in this file.

## Code facts

**Writer in one paragraph (verified).** Each head row (128 channels) is split in 8 blocks of 16. Per block:
`amax = max |v|`, scale code = E4M3 nearest-even of `max(amax, 6*2^-9) / 6`, saturating at 448
(`include/basalt/kernels/kv_fp4.cuh:13`, `:50-52`); element code = E2M1 nearest of `clamp(v / s, -6, 6)` with `s` the decoded
scale (`kv_fp4.cuh:55-57`, thresholds `:22-34`). Keys are first turned by a normalized 128-point Walsh-Hadamard transform,
values are stored as they are (`kernels/prep.cuh:203-224`, transform `:180-199`).

1. **Block scale rule (verified).** `kv4_group_scale` (`kv_fp4.cuh:50-52`) is `e4m3(max(amax, 6*2^-9) / 6)`: nearest, ties to
   even code, floor `6*2^-9` so an all-zero block gets a finite scale (code 0x01), saturation at 448 so the code never leaves
   the finite range. The scale can round up or down. E4M3 has 3 mantissa bits, so the rounding error is up to +-6.25 % of the
   scale just above a power of two (+-3.1 % just below the next one). When it rounds down, the block's maximum maps to more
   than 6 and is clipped to 6 (`kv_fp4.cuh:55-57`): the largest element loses up to 6.25 % of its value. When it rounds up,
   the grid is coarser than needed and the E2M1 code 7 (6.0) is not reached.
2. **No second-level scale (verified).** A row is 64 B of E2M1 codes, 8 B of E4M3 block scales and 8 B of zero padding
   (`prep.cuh:203-224`, `kKvNvfp4RowBytes` at `include/basalt/models/inkling2/kernels.hpp:23`). There is no per-row or per-tensor
   float scale (the "global scale" is 1). Range is not the limiting factor: keys have norm <= `qk_clip` = 22.627 = 16 sqrt 2
   (`kernels.hpp:110`, applied as `f = min(qk_clip / norm, 1)` at `ops.cu:~300` and `prep.cuh` `q_heads`), so the per-element rms is
   <= 22.63 / sqrt(128) = 2.0; values are RMS-normalised to 1 (`ops.cu` `rsqrtf(ss / kHeadDim + eps)`); the E4M3 normal range is
   2^-6 .. 448. Precision is the limit: 3 mantissa bits give a relative step of 1/8 to 1/16 on the scale and E2M1 has 1 mantissa bit
   (neighbouring magnitudes differ by 33 % to 100 % of the value, steps 0.5, 1, 2 on the 0..6 grid).
3. **E2M1 rounding (verified).** Nearest, ties to the even code, saturating at 6 (`kv_fp4.cuh:22-34`, `:55-57`):
   `a<=0.25 ->0, <0.75 ->1, <=1.25 ->2, <1.75 ->3, <=2.5 ->4, <3.5 ->5, <=5.0 ->6, else 7`. Qwen's `cvt.rn.satfinite.e2m1x2` is
   the same nearest-even rule (`/tmp/inkling-up/qwen/engine/src/attention.cu:63-72`, see 7). The division `v / s` is a true fp32 divide.
4. **No special handling of the first tokens (verified).** `store_kv_nvfp4` (`prep.cuh:203`) takes no position argument, and
   none of its four call sites passes one (`ops.cu:308`, `glue.cu:746`, `attn.cu:1724` and `:1734`); a search for a position test
   in that function finds none. The "sink" is a learned per-head logit that only enters the softmax denominator
   (`kernels/kv_nvfp4_parity.cu:144-186`, `cpu_attention`: `denom = exp(sink - m)`), not a BOS cache entry, so the first token is
   quantized like any other. The newest tokens are NVFP4 too: the fused decode kernel reads the window's own rows "rounded as
   the cache stores them" from shared memory (`attn.cu:1613-1620`), so there is no fp16 tail.
5. **Prefill and decode use the same writer (verified).** Prefill: `prompt.cpp:703-737` builds `AttnPrep` and calls
   `attn_prepare` (`ops.cu:749`, kernel `ops.cu:258-345`), which calls `store_kv_nvfp4` at `ops.cu:308`; the prompt's own keys
   are read back as NVFP4 by `kernels/attn_prompt.cu:234`. Decode: `glue.cu:726-750` (`store_kv_nvfp4` at `:746`) and the fused
   kernel `attn.cu:1724-1737`.
6. **Drafter KV is not NVFP4 (verified).** `dspark.cpp:58`: `full_cell_bytes = int8 ? 2*(kKV+kKvScaleBytes) : 2*kKV*2`, i.e. fp16
   or int8. `kernels/dspark.cu:770` `store_kv_row` writes fp16 or int8 cells. Under `--kv nvfp4` only the main model's full
   visits change.
7. **Qwen's writer is the same rule (verified) and does not show a better writer (verified numbers, interpretation is mine).**
   `engine/src/attention.cu:63-72` `store_fp4`: scale = `e4m3(amax/6)` (nearest, saturating), codes `cvt_e2m1x2(x * inv)` with `inv = 1/sf`
   (a multiply, where Inkling divides; this can differ in the last bit of the quotient), 16-wide blocks, global scale 1, 144 B rows
   for 256-dim heads (128 B codes + 16 B scales), no rotation, K and V both NVFP4, no `6*2^-9` floor (it maps `sf == 0` to 0).
   Its measured cost is KL 0.0401 vs 0.0369 for FP8 (x1.09, `docs/decisions.md` P4-11), against Inkling's 0.00665 vs 0.00431 (x1.54,
   `docs/kv-precision.md`), and a BFCL loss of -11 of 400 questions (P7-9). So the Qwen writer is not better. Qwen is less sensitive
   because most of its layers are linear attention. Both numbers are KLD of different models on different data: not comparable
   in absolute terms.
8. **Rotation (verified).** K is rotated by the normalized WHT128 in the writer (`prep.cuh:203-208`) and Q is rotated in prep
   (`prep.cuh:259`, `ops.cu:333`) so that `rot(q).rot(k) = q.k` up to float rounding. V is not rotated. Sliding-window visits stay
   FP8 under `--kv nvfp4` (`session.cpp:1500-1504`, `model.cpp:102-107`).

**Further facts the tool depends on (verified).**
- `tau_of(p) = 1 + 0.1 ln(max((p+1)/8192, 1))` (`prep.cuh:34`, `log_floor` 8192 and `log_alpha` 0.1 at `kernels.hpp:111`) scales
  q and r of full-attention layers. A key error is multiplied by tau in the logits: x1.14 at 32K and x1.35 at 256K (computed from the
  formula).
- Wikitext KLD runs use 512-token contexts (`docs/kv-precision.md`), so every key lies inside the 1024 "near" range. The 0.00665 vs
  0.00431 gap there is a short-range effect. A hybrid near-tail (recent keys in a finer format) would remove almost all of it and must
  NOT be judged by that metric alone; use the depth test (test 7 in `docs/quality-run-plan.md`) at depth.
- Header and padding: the 8 pad bytes are free in the shipped layout. The offline tool uses them for the `sidecar4` option and
  the `fp16scale` option needs 16 B for scales: both change the reader, so they are evaluation only.

## Candidates

Filled by FEAT-003 from the offline tool run. Quantizer registry in `tools/nvfp4-accuracy/nvfp4_eval.py`:

| name | rule | bytes K+V / position / kv head | reader change |
|---|---|---|---|
| `legacy` | shipped writer | 160 | none |
| `mse` | best of scale codes {c0, c0-1, c0+1, c4, c4-1, c4+1} by block SSE (c0 = amax/6 rule, c4 = amax/4 rule); ties keep c0 | 160 | none |
| `f6` | best of {c0, c4}: Four Over Six (arXiv 2512.02010) | 160 | none |
| `fp16scale` | scale amax/6 stored as fp16 | 160 | yes |
| `sidecar4` | 4 largest |x| per row kept in FP8 in the pad bytes | 160 | yes |
| `k8v4` | K fp8, V legacy | 208 (+30 %) | yes |
| rotation options | K `r128` (today), `r16`, `r0`; V `v0` (today), `v128`, `v16` | | V rotation: yes |

Reference formats: `fp16` (exact), `fp8` (unit-scale E4M3, 256 B), `legacy`.

## What the offline tool decides

Filled by FEAT-003. Tool: `uv run --with numpy python tools/nvfp4-accuracy/nvfp4_eval.py --dump DIR --out OUT`.

Attention model (also in `--help`): for query head h of kv head h//3 at sampled position p,
`logit_j = (1/sqrt 128) q.k_j + (p-j < 1024 ? sum_d r[d] table[d][p-j] : 0)` over keys j <= p, softmax over those keys and the
per-head sink logit (denominator only), `o = sum p_j v_j`. q and r already carry the qk_clip/rel_clip and tau scaling. The output
gate (elementwise sigmoid) is omitted: it scales reference and test the same way. Q is not rotated in the dump; the tool rotates q
and k together with the rotation of the format under test.

Metrics: NMSE of K (in the rotated domain) and V per (visit, kv head); per (visit, query head, sampled position) relative
output error, mean absolute logit error and KL(p_ref || p) over keys plus sink; medians and p95 over positions; region oracle
substitution (first 64 positions, near = last 1024, rest) to decide the hybrid-tail question. Reference is fp16 (the dump);
fp8 and legacy are also used as references. fp16 storage of the dump adds <= 2^-11 relative error, three orders below the NVFP4
error.

Implementation notes and deviations (verified by the selftest):
- E4M3 and E2M1 are implemented in numpy without ml_dtypes (126 positive finite E4M3 values, nearest, ties to even code).
  The WHT uses the CUDA butterfly order, so the rotated values are reproducible in float32.
- Candidate order for `mse` is c0, c0-1, c0+1, c4, c4-1, c4+1 (c0 first, so the legacy code wins ties, which the plan text
  required but its listed order contradicted). Block SSE uses the specified `((p0+p1)+(p2+p3))` fma-chain order; the fma is
  emulated through float64 (double rounding differs from a true fma in rare cases), and the C++ reference in FEAT-002 may
  contract `v - dq` differently, so exact SSE ties between candidates are the only place the two can disagree.
- Selftest finding: on t(2) heavy-tailed blocks `mse` is strictly better than `legacy` on only 45.7 % of blocks (67.7 % on gaussian
  blocks; total heavy-tailed SSE ratio 0.902), because a block dominated by one outlier often has all candidates produce the same
  codes. The plan's "strict majority on heavy-tailed blocks" therefore does not hold; the selftest asserts a strict majority on the
  pooled set and on gaussian blocks and a lower total SSE on heavy-tailed blocks. Synthetic-data numbers are not model results.

Dump size check: 8 visits x (K+V 2 x 32768 x 8 x 128 x 2 B) = 1,073,741,824 B; Q 3,145,728 B; r 786,432 B; sink 49,152 B;
table 524,288 B; qpos 256 B; total 1,078,247,680 B (about 1.00 GiB), checked in `--selftest`.

## Open points for the user

Filled by FEAT-003.
