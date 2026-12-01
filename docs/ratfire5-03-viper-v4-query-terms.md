# RATFIRE Viper V4: narrow query representation on the stored f6 NVFP4 keys (offline, real dump)

Date 2026-11-30. Question: if QK runs on `mma.kind::mxf4nvf4` (E2M1 keys with their E4M3 block scales, no key decode), what does
the query need to look like? X1 (patch 0009) used one E2M1 term and was too inexact (kernel max_rel ~0.05). Hypothesis: a
residual two-term query (Q = Q1 + Q2, each E2M1 with its own E4M3 scale a block of 16) costs two MMA passes and removes nearly
all the extra error.

Method (`tools/viper/q_repr_study.py`, runs on the host against the private 32K coding dump, nothing copied to the Mac): stored
keys = f6 writer, r128 rotation, dequantised (the MMA multiplies the two block scales and accumulates in fp32, which an fp32 dot
of dequantised values models up to summation order); stored V = f6, exact, shared by every candidate; relative bias and
sink as the model. Visits 0, 2, 7 (layers 5, 17, 23), every 4th sampled position (16 per visit), all 24 query heads, 1,152
(visit, position, head) samples. Reference = fp16 rotated query . stored key (today's reader arithmetic). KL is
KL(p_ref || p_cand) over keys + sink. Raw: `results/ratfire5/v4-q-repr-study.md`.

| candidate | mean abs logit error (median / p95) | KL (median / p95 / mean) | attention output rel error (median / p95) | MMAs a 16x8 tile, K=128 |
|---|---|---|---|---|
| production f6 K,V vs fp16 K,V (the error to compare with) | 0.184 / 0.312 | 0.0202 / 0.0814 / 0.0294 | 0.0618 / 0.235 | |
| fp8 query, one E4M3 a element, no scale | 0.057 / 0.110 | 8.7e-4 / 3.6e-3 / 1.3e-3 | 0.0128 / 0.0603 | |
| E2M1 x1 (X1) | 0.203 / 0.371 | 0.0112 / 0.0497 / 0.0167 | 0.0445 / 0.232 | 2 |
| **E2M1 x2** | **0.0185 / 0.0366** | **9.5e-5 / 4.2e-4 / 1.4e-4** | **0.0038 / 0.0202** | 4 |
| E2M1 x3 | 0.0021 / 0.0036 | 1.3e-6 / 3.9e-6 / 1.6e-6 | 0.00043 / 0.0022 | 6 |
| E0M3 x1 (undocumented) | 0.181 / 0.335 | 8.9e-3 / 0.034 / 0.012 | 0.0389 / 0.195 | 2 |
| E0M3 x2 (undocumented) | 0.0122 / 0.0224 | 4.1e-5 / 1.5e-4 / 5.6e-5 | 0.0027 / 0.0133 | 4 |

Reading:
- One E2M1 term adds KL 0.011, 55% of everything the cache format already costs: X1's rejection stands.
- Two E2M1 terms add KL 9.5e-5, 0.5% of the production error (output 6% of it), and a documented instruction only. Three terms
  are exact for practical purposes (1.3e-6). E0M3 buys about 2x less error per term but needs the patched, undocumented SASS: not
  worth it when the documented two-term form is already two orders below the cache error.
- Per-element FP8 query without block scales is worse than two E2M1 terms (KL 8.7e-4, 9x higher).
- Cost side: two terms = two m16n8k64 passes, 4 OMMA a tile instead of 8 HMMA k16, and the key decode plus the fp16 key tile in
  shared memory disappear. The 3.3 us/chunk-class V decode and PV stay. X1 measured 234 us at 262K when d1 was 339 us (old
  figures, `docs/kv-precision.md`); today's d1 is about 290 us with a load floor of about 240 us, so even a two-term X1 sits on
  the floor if it still hides the 4 OMMAs (the tensor pipe is nowhere near its limit).

Caveats: 3 visits of one 32K prompt (no 128K/256K); queries here are the unrounded fp16 dump, and the real kernel also
quantises the *scales* of Q to E4M3 inside each term (modelled) and accumulates the two terms' fp32 results (order matters at
the 1e-7 level only); the model above checks the QK path, not tool calls or coding quality, which need the pre-registered
gates (V6) on a built reader.

Next: port X1 (patch 0009) onto the current d1 as `VER 4` with the number of query terms as a parameter (2), parity against the
CPU reference (not bitwise: this changes numerics), then bench against d1 and the SoA d1.

## The kernel (patch 0066, `BASALT_ATTN_D_X1=1`, EXPERIMENTAL, off by default)
`attn_nvfp4_d_kernel<BM, 4>`: d1's schedule (2-stage ring, same softmax, same V decode and PV) with the K decode and the fp16
key tile gone. The prologue quantises the query to two E2M1 terms per 16-dim block (term 1 = E4M3 scale amax/6, codes by
`cvt.rn.satfinite.e2m1x2`; term 2 = the same on the residual), stages codes and scale bytes in the ring, and builds the
`mma.sync.kind::mxf4nvf4.block_scale.scale_vec::4X.m16n8k64` A fragments (operand layout from patch 0009, which X1 validated).
QK reads the K words and their eight scale bytes straight from the raw ring rows, two MMAs a key tile and k64 step into
one fp32 accumulator, then multiplies by `scale * log2e` in fp32. Documented instruction only (no E0M3). Compatible with the SoA
read (`nvfp4_soa`) because only the ring's fill changes.

Parity (`inkling2_kv_nvfp4_parity`, `BASALT_ATTN_D_X1=1`, 32k/64k/128k, T = 1..8, full and window): all `invariant=1`
(each row alone equals its row in the window), `launch_bound=1`, `batch=1`, finite. Against the CPU reference max_abs about
7e-5 and max_rel about 0.005-0.0067 (d1: 9e-6 and 7e-4; one-term X1: max_rel 0.05). Hashes differ from d1 by design.

Bench (`inkling2_kv_nvfp4_parity --kivi --bench`, production stopped and restored, four alternating runs, median us of the
"read alone" lines; `results/ratfire5/v4-x1-bench.txt`; the SoA columns repack the cache and use `nvfp4_soa`):

| keys / rows | d1 80 B | d1 SoA | x1 80 B | x1 SoA | x1 vs d1 | x1+SoA vs d1 |
|---|---|---|---|---|---|---|
| 262,144 / 1 | 296 | 279 | 285 | 244 | -4% | -18% |
| 262,144 / 3 | 311 | 270 | 274 | 257 | -12% | -17% |
| 262,144 / 8 | 352 | 336 | 315 | 273 | -11% | -23% |
| 131,072 / 1 | 160 | 137 | 142 | 124 | -11% | -22% |
| 131,072 / 3 | 160 | 145 | 145 | 131 | -9% | -18% |
| 131,072 / 8 | 198 | 191 | 172 | 148 | -13% | -25% |
| 65,536 / 1 | 74 | 73 | 70 | 61 | -6% | -17% |
| 65,536 / 3 | 76 | 74 | 66 | 64 | -13% | -16% |
| 65,536 / 8 | 95 | 94 | 80 | 82 | -16% | -13% |
| 32,768 / 1, 3, 8 | 42, 50, 62 | 42, 44, 56 | 38, 40, 48 | 37, 38, 47 | -12..-22% | -14..-24% |

Reading: the two effects stack. X1 alone takes 4-16% off, mostly at 3-8 rows (it removes the exposed key decode and its
barrier, and the QK is four OMMA a tile); the SoA load floor adds the rest at 131k and 262k. Combined: -13% to -25%, -17% to -23%
at the 3-8-row windows that matter. At 13-25% of window time this is about 2-6% of the window before run-to-run noise.
The NVFP4 arithmetic stays the reference: nothing here is adopted. Open before any adoption (V6): full-vocabulary target KLD,
speculative acceptance, coding and retrieval gates, batch composition, checkpoint/park/rollback (SoA only), and 128k-256k
numerics (the offline study covers one 32K prompt).
