# WS-D (P7-3): NVFP4 key quantization study, pre-registration and result
Status of this file: **pre-registration**. The sections `Question` to `Decision rule` were written and committed before any experiment ran
(commit message of that commit says so; no script of this study had been executed on the dump at that point). Results are appended below
the line `## Results` in a later commit. Nothing in the pre-registered sections is edited after the results exist; deviations go in
`## Deviations` with the reason.
Tags: **verified** = read from a file in this repository; **estimate** = derived by reading, not measured; **measured** = produced by
the script of this study (`results/<date>-nvfp4-key-study/`). CPU only. No GPU, no service and no host write was used.

## Question
`docs/status-brief-2026-11-29.md` section 7 finding 5: centering (0.43x logit error of shipped NVFP4) and query-weighted scale plus per-row
gain (0.48x) were tested offline, "none approaches kivi5"; **per-channel smoothing and a scale+offset around NVFP4 codes (fits the 8 pad
bytes) were not tested**. Decision 3 of the brief: try NVFP4 keys with per-channel affine scaling in the pad bytes, or stop format work at
kivi5. This study answers it offline with one bounded run.

## Time box
One workflow step, at most 6 h wall clock from the commit of this file. The full experiment run is at most 2 h wall clock (18-core Mac,
one process per visit). If the run exceeds 2 h it is stopped, the visits that finished are reported, and the decision is **close**
(an unfinished run cannot authorize CUDA). No variant is added after the first result is seen, and no second run is made to "improve"
a variant. A variant the author thinks of afterwards may be reported under `## Post-hoc (not part of the decision)` only.

## Data (verified: read from the host listing; not yet read as data at pre-registration time)
Patch 0010 dump `dump32k` on esnixi (`/home/celes/inkling-evidence/nvfp4-accuracy/dump32k`, 1,078,247,680 B, 8 visits = layers
5, 11, 17, 11, 17, 11, 17, 23, one coding prompt of 32,768 tokens, 64 sampled query positions 1024 + 508 i). Copied read-only with `scp`
to a temp dir; the whole dump is used (not a sample). **It is the only real K/V/Q dump that exists: one sequence.** Held-out here
therefore means disjoint positions of the same sequence, not a different sequence. This is a limitation of the evidence, stated again in the result.
Visits 1, 3, 5 are layer 11 and 2, 4, 6 are layer 17 (same weights, different hidden state).

## Strict split
- **Calibration half:** key positions j < 16,384 and query indices with position < 16,384 (31 of 64 queries). Everything that is fitted
  is fitted on the calibration half of the same visit only: per-channel mean and standard deviation, query second moments, sink/gain
  fits, the choice of sensitive (visit, kv head) pairs.
- **Held-out half:** the 33 queries at positions >= 16,384. They attend all keys <= their position. Keys j >= 16,384 never entered any
  fit. (Keys j < 16,384 were used for the per-channel statistics, as a deployed static table would be.) K NMSE on keys j >= 16,384 is reported separately.
- **Visit split:** the one discrete choice that is made among variants (the base variant of the allocation experiment) uses
  the calibration half of visits 0 to 3 only. The decision metrics must pass on all 8 visits and also on visits 4 to 7 alone.
- Per visit decision metrics use held-out queries only. No number computed on calibration queries is a result, except in a table labelled "calibration".

## Evaluation
Attention model, tools and reference: exactly `tools/nvfp4-accuracy/nvfp4_eval.py` (`_bias_dense`, `_softmax_parts`, `_out`, `_relerr`):
relative bias, learned per-head sink in the denominator only, fp16 dump as reference, output gate omitted. K variants alter only K.
- **Logit KL**: KL(p_ref || p) over keys plus sink per (query, query head). Primary: mean over held-out queries, 24 heads, then over visits ("agg KL").
- **Output error**: `||o - o_ref|| / ||o_ref||`, (a) K-only (V fp16), primary, and (b) with V = NVFP4 f6 r0 (the kivi5 V side, identical for all rows).
  Median and p95 over (query, head) are reported; the decision uses the median of (a).
- **Mean absolute logit error** is reported.
- **Bytes per position**: K row bytes plus V row bytes, x 8 kv heads x 8 visits, from the layout, plus fixed bytes (tables, rings), exactly as `kv_sweep_quant.py` counts them. kivi5 = `g128b5a` K (84 B amortized incl. 512 B group metadata per 128 positions) + 80 B V = 10,496 B, plus open buffer.
- **Harness sanity check (not decisional):** the same code run on all queries must reproduce the earlier sweep medians for `legacy|r128` (KL 3.84e-2) and `g128b5a|r0` (KL 2.50e-3, `docs/kv-format-sweep.md`) within 10 %; otherwise the discrepancy is reported and the numbers are flagged.

## Reference rows
`fp8` K (r0), shipped `legacy|r128`, `f6|r128`, `f6|r0`, and **kivi5 = `g128b5a|r0` with the fp16 open group** (keys j >= 128 floor(p/128) fp16), V irrelevant to KL.

## Variants (registered list; each codec variant runs in both domains r0 and r128 unless noted)
All keep the K row at <= 80 B (64 B E2M1 codes, 8 B E4M3 block scales per 16, <= 8 B other). Base codec `f6` (shipped writer rule of kivi5's V side). x = key in the stored domain.
| id | name | definition | per-row metadata beyond the 8 B scales | static tables (per kv head, per visit) |
|---|---|---|---|---|
| A1 | `ctr` | per-channel mean mu_c (fp16, calibration keys) removed, restored on read; q.mu added as an exact constant per query | 0 | 256 B |
| A2 | `aff05` | per-channel affine smoothing x' = (x - mu_c)/s_c, s_c = sd_c^0.5 / geomean(sd^0.5), fp16; read as dq'*s_c + mu_c (equivalently q' = q*s_c plus the constant q.mu) | 0 | 512 B |
| A3 | `aff10` | as A2 with exponent 1.0 | 0 | 512 B |
| B1 | `boff` | per-block offset: block mean of x, nearest E4M3, stored in the 8 pad bytes; codec on x - off_b | 8 B (the pad) | 0 |
| B2 | `rowaff` | per-row fp16 offset (row mean) and per-row fp16 gain g = <r,d>/<d,d> on the residual r = x - m, 4 B of the pad | 4 B | 0 |
| B3 | `gain` | existing per-row fp16 gain only | 2 B | 0 |
| C1 | `qw` | query-weighted scale selection among the 6 `mse` candidates minimising sum w (x-dq)^2, w = per-channel query second moment of the calibration queries (in the smoothed domain: w c s_c^2) | 0 | 256 B |
| C2 | `qw+gainq` | C1 plus per-row fp16 gain weighted by w | 2 B | 256 B |
| D1 | `aff05+qw+gainq` | A2 + C2 | 2 B | 768 B |
| D2 | `aff10+qw+gainq` | A3 + C2 | 2 B | 768 B |
| D3 | `aff05+boff` | A2 then B1 on the smoothed row | 8 B | 512 B |
| E1 | `ctr+sink` | A1 plus learned-sink compensation: per (visit, query head) logit gain g_h and sink shift d_h fitted on calibration queries (g = prob-weighted least squares of reference logits on read logits; d = mean log ratio of reference to read sink probability after g), folded into q scale and the sink value (zero per-key cost) | 0 | 256 B + 4 B per query head |
| E2 | `aff05+qw+gainq+sink` | D1 plus the E1 compensation (full stack) | 2 B | as D1 + 4 B per query head |
| N1 | `ctr-nocomp` | **negative control**: A1 with the constant q.mu dropped (relies on shift invariance, which the sink breaks). Not eligible, shows the sink compensation matters | 0 | 256 B |
| F1 | `alloc5(base)` | the base variant, with the 5 (visit, kv head) pairs whose calibration-half K error (summed KL) reduction by fp8 K is largest promoted to fp8 K (+48 B per position per pair: 5 pairs = +240 B, 10,480 B/pos, within kivi5's 10,496). base = lowest calibration-half agg KL among A1..E2 on visits 0 to 3 | per pair | + base tables |
| F2 | `alloc-visit1(base)` | as F1 but one whole visit promoted (8 pairs, +384 B, 10,624 B/pos): over kivi5's bytes, so **ineligible**; reported to show the cost of visit-level allocation | | |
Query-side exactness: A and D/E variants need q' = q * s_c and a per-query scalar q.mu in the decode prologue; the offline evaluation computes the same logits in fp32 from the dequantized key (identical up to fp32 rounding).

## Reader complexity and SM120 compatibility rubric (assessed by reading, **estimate**, written before results)
Extra work per key per kv head in the decode reader beyond today's E2M1 unpack + E4M3 scale (qualitative classes):
- class 0: none per key (only Q-prep or constants): A1, A2, A3 (q' = q*s_c, q.mu per query), C1, E1, E2 (writer-side only or per-query).
- class 1: one extra scalar multiply per key (row gain on the dequantized row or on the logit): B3, C2, D1, D2 (fold into the logit: 1 FMA per key per query head).
- class 2: per key add of an offset term to the logit: B2 (offset m * sum(q) per query, 1 FMA per key per query head, same as class 1 plus 1 scalar decode).
- class 3: eight per-block offsets per key: B1, D3: logit += sum_b off_b * qsum_b, a rank-8 correction (8 FMAs per key per query head or one extra K=16 MMA after an E4M3 to fp16 decode of 8 values).
- Mixed-precision allocation (F1): a second K row type (128 B fp8) for the promoted (visit, head) pairs, selected per (visit, head) by a launch-constant: a code path per format, not per key.
SM120 `mma.kind::mxf4nvf4.block_scale` / E2M1 path: **native** if K operand elements stay E2M1 with the E4M3 block scales unchanged and every additional term is a per-query or per-key scalar added to the accumulator; **partial** if an extra non-MMA correction pass over keys is needed (class 3) or if the extra metadata makes the row exceed 80 B or lose 16 B alignment; **not compatible** if the codes are not E2M1. The shipped decode reader uses E2M1 to fp16 expansion and HMMA (readers d1-d3), and Q quantised to NVFP4 is the experimental x1 reader (about 5 % kernel error, `docs/nvfp4-reader-d-resources.md`, `docs/prefill-attention.md`): any variant that scales Q by s_c changes what x1 would quantise. This is stated, not measured.

## Decision rule (pre-registered)
**Authorize a CUDA implementation of variant V only if all hold; otherwise close the branch and document the negative result.**
1. **Memory:** shipped bytes per position <= 10,496 (kivi5's) and fixed bytes (static tables, extra rings) <= kivi5's fixed bytes (4 MiB open ring per slot, 8 MiB staging per card, group metadata array). V must be in the registered list and eligible (not N1, F2).
2. **Accuracy, compelling:** held-out agg KL(V) <= 0.70 x agg KL(kivi5), and the upper end of the paired bootstrap 95 % interval of that ratio (1,000 resamples of the 33 held-out queries, shared by all rows, seed 0) is <= 0.85.
3. **Output:** held-out median K-only output error(V) <= 0.85 x that of kivi5.
4. **No visit regression:** in each of the 8 visits, held-out mean KL(V) <= 1.10 x kivi5's; and the criteria 2 and 3 also hold on visits 4 to 7 alone.
5. **Reader and hardware:** reader class <= 1 for a plain variant (class 2 only with the logit-fold form above) and SM120 compatibility **native** or **partial**; the row stays 16 B aligned at <= 80 B.
A variant that meets 2 to 4 but fails 1 or 5 is reported as "accuracy-positive, not authorized". If no variant meets all five, the branch is closed. A tie, an unfinished run, a failed
sanity check (above) or a missing visit is not an authorization. The thresholds are fixed here and are not tuned after the numbers exist.
The per-variant tables report, for every row of the registered list: agg KL and ratio to kivi5, output error (K-only and with V f6), bytes per position, fixed bytes, reader class, SM120 class.

## Reproduction (command, fixed here)
`bash tools/nvfp4-accuracy/run_key_study.sh DUMP_DIR` (runs the self-test, then the study, one process per visit, writes `results/<date>-nvfp4-key-study/`).
Self-test only: `uv run --with numpy python tools/nvfp4-accuracy/key_study.py --selftest`.

## Ledger update section (for `docs/execution-ledger.md`, not edited by this workstream)
To be filled with the result in the results commit.
