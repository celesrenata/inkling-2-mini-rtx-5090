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
