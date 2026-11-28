# NVFP4 KV accuracy: code facts and offline evaluation

Goal: raise the accuracy of the NVFP4 KV cache (flake attr `basalt-nvfp4kv-d1`, patches 0001 to 0006) without changing the
byte layout the readers decode. `Code facts` is read from source. `Candidates`, `What the offline tool decides` and `Open points` are written before any
measurement: all gains are estimates. The run plan is `nvfp4-accuracy-run-plan.md`.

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
Ranked by expected gain per byte and per microsecond. Today: fp8 is 16 KiB and NVFP4 10 KiB per position. Every "predicted gain" is an **estimate** and names its basis. None of it was measured on a GPU or on real model data: **nothing ran on a GPU** for this file. The offline tool (section below) turns the estimates into numbers once a dump exists.

| # | Candidate | Bytes per position | Reader change | Writer cost | Predicted accuracy gain (estimate) | Status in this change |
|---|---|---|---|---|---|---|
| 1 | Per-block scale search: `mse` (best of 6 neighbouring E4M3 scale codes by block SSE) and `f6` (Four Over Six, arXiv 2512.02010). E2M1 steps are coarser near the top of the range, so mapping the block maximum to 4 instead of 6 for some blocks, and picking the best of neighbouring scale codes, cuts block MSE | 10 KiB (0 more) | none | a few us a layer (estimate; the parity `--bench` measures it) | 5-15 % lower K and V reconstruction MSE (estimate; basis: the paper's block-MSE argument and the synthetic check in `nvfp4_eval.py --selftest`, where `mse` beats `legacy` on 67.7 % of gaussian blocks and 45.7 % of t(2) blocks, total heavy-tailed SSE ratio 0.902; synthetic data, not the model) | **Implemented** in patch 0011 (`BASALT_NVFP4_WRITER=mse` or `f6`) |
| 2 | Key rotation choice: `r16` and `r0` against today's `r128`. With a per-16 scale, a full 128-point rotation spreads an outlier over blocks and removes the advantage of per-block scales | 10 KiB | none | writer plus Q prep only | Sign unknown (estimate: no basis for a size) | **Implemented** as selectable modes in 0011 (`mse+r16`, `mse+r0`, ...); the offline tool picks |
| 3 | Near-tail hybrid: FP8 ring of the last about 1,040 positions per full visit, read with the existing windowed FP8 reader and merged with the NVFP4 far read through the split-combine | +about 16 MiB total, constant (estimate, below) | yes, in three readers (`attn.cu`, `attn_nvfp4_d.cu`, `attn_prompt.cu`) plus the merge | a second write per row | Removes the near-range error, which dominates the 512-token wikitext metric (estimate; basis: every key of a 512-token context lies in the near range, `kv-precision.md`) | **Not implemented**: needs a reader split and merge and cannot be validated without a GPU. The tool's region breakdown measures how much error it would remove |
| 4 | fp16 per-block scale in the 16 B scale area (80 B row kept) | 10 KiB | yes (scale decode) | small | Removes scale rounding; small once `mse` picks the best E4M3 code (estimate) | **Not implemented**; measured offline as `fp16scale` |
| 5 | First 64 positions in FP8 (sink block, about 1 MiB, estimate) | +about 1 MiB total | yes | small | Only if the region breakdown shows the first positions dominate (estimate: unlikely, Code facts item 4) | **Not implemented** |
| 6 | V rotation (`v128`, `v16`) | 10 KiB | yes: rotate back in three reader epilogues before the gate | writer | Expected small: values are RMS-normalised (estimate) | **Not implemented**; measured as `v128` / `v16` |
| 7 | Outlier sidecar in the 8 pad bytes (4 largest abs values per row in FP8) | 10 KiB | yes | writer | Unknown (estimate: helps rows with one dominant element) | **Not implemented**; measured as `sidecar4` |
| 8 | K in FP8 for the most sensitive visits or all (`k8v4`) | 13 KiB (+30 %) | yes: mixed-format path | writer | Removes the K share of the error (estimate; the per-visit table shows whether a few visits carry it) | **Not implemented**; measured as `k8v4` |
| 9 | Literature: KIVI / KVQuant per-channel key scales and QuaRot-style rotation. Rotation is covered by 2. Per-channel K scaling needs a calibration table per visit | n/a | yes | n/a | n/a | Out of scope |

Row 3's constant (estimate): 1,040 positions x 8 visits x 2 (K and V) x 8 kv heads x 128 channels x 1 B FP8 = 17.0 MB, about 16 MiB; FP8 scale bytes not counted.

Quantizer registry in `tools/nvfp4-accuracy/nvfp4_eval.py`:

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
Tool: `uv run --with numpy python tools/nvfp4-accuracy/nvfp4_eval.py --dump DIR --out OUT`. After the dump run (run plan step 1), the report decides the points below. **The thresholds are proposals for the user and are fixed here, before any number exists, so they cannot be tuned after seeing the report.**

| Decision | Rule (proposal) |
|---|---|
| (a) Recommended default writer mode | The mode with the lowest median attention-output error across the 8 visits, if its median error is at least 5 % lower than `legacy` and its p95 is not higher than `legacy`'s. Otherwise keep `legacy` |
| (b) `r16` or `r0` against `r128` for K | Per visit, by the same median/p95 rule against `mse+r128` (or the mode chosen in (a)) |
| (c) Hybrid near tail | Go if the near region (last 1,024 positions) carries at least 50 % of the `legacy` output error at 32K. No-go otherwise |
| (d) K in FP8 on some visits | Go for a visit if its K error share is clearly above the others in the per-visit table (proposal: more than twice the median visit's share); no-go if the shares are even |
| (e) A reader change (`fp16scale`, `v128`, `sidecar4`) | Open a reader-change item only if a candidate gives a further reduction of at least 10 % over the best writer-only mode |

Attention model (also in `--help`): for query head h of kv head h//3 at sampled position p,
`logit_j = (1/sqrt 128) q.k_j + (p-j < 1024 ? sum_d r[d] table[d][p-j] : 0)` over keys j <= p, softmax over those keys and the
per-head sink logit (denominator only), `o = sum p_j v_j`. q and r already carry the qk_clip/rel_clip and tau scaling. The output
gate (elementwise sigmoid) is omitted: it scales reference and test the same way. Q is not rotated in the dump; the tool rotates q
and k together with the rotation of the format under test.
Metrics: NMSE of K (in the rotated domain) and V per (visit, kv head); per (visit, query head, sampled position) relative
output error, mean absolute logit error and KL(p_ref || p) over keys plus sink; medians and p95 over positions; region oracle
substitution (first 64 positions, near = last 1024, rest) to decide the hybrid-tail question. Reference is fp16 (the dump);
fp8 and legacy are also used as references.

**Limits of the offline decision.**
- The dump covers one prompt of 32K coding tokens and 64 sampled query positions per visit (default `from=1024,every=508`). Depth effects at 128K and 256K are not covered; the tau factor grows from x1.14 at 32K to x1.35 at 256K (computed), so the key error matters more deeper.
- The output gate is omitted.
- The dump is fp16 (rounding adds up to 2^-11 relative error, three orders below the NVFP4 error).
- The offline metric is the attention-output error of single layers, not KLD of the model's logits. A mode that wins offline can still fail on KLD: steps 3 and 4 of the run plan are the check.
- The wikitext 512 metric is blind to depth effects, and a near tail would drive its gap to about zero without saying anything about depth. Judge a hybrid tail with the teacher-forced test at 128K and 256K.
- Synthetic-data numbers from the selftest are not model results.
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
Not decided here.
1. **Bytes for accuracy.** How many bytes per position will you trade? Today fp8 is 16 KiB, NVFP4 10 KiB, K8V4 13 KiB (+30 %). A hybrid near tail adds a constant of about 16 MiB (estimate), not a per-position cost. Writer-only candidates (1 and 2) cost nothing.
2. **Accuracy target.** Either wikitext KLD near fp8's 0.00431 (NVFP4 today 0.00665), or a teacher-forced (test 7) KLD at depth below a value you name. Today NVFP4 against fp8 is 0.00636 / 0.00862 / 0.00509 / 0.01002 at 32K / 64K / 128K / 256K (`results/2026-11-27-quality-full`, measured; the gate there is 0.01).
3. **Hybrid tail.** Is it acceptable even though it makes the 512-token wikitext metric uninformative (all keys would sit in the FP8 ring)? Without it, only the writer-only candidates can be validated.
4. **Thresholds.** Are the proposals in `What the offline tool decides` (5 % / 10 % / 50 %) acceptable?

The GPU steps that produce the numbers are in `nvfp4-accuracy-run-plan.md`. **Nothing ran on a GPU** for patches 0010 and 0011 or this file.

## GPU result, 2026-11-28 (`results/2026-11-28-nvfp4-writer/`)
> **Correction (patch 0012, read from code, not measured).** The prompt path of the engine stored keys and values with the shipped writer whatever `BASALT_NVFP4_WRITER` said, and rotated the queries with the variant's rotation. Cause: `attn_prepare_kernel` in `src/models/inkling2/kernels/ops.cu`, line 315 in the tree with patches 0001..0006, 0010, 0011, called `prep::store_kv_nvfp4(row, val, f, which == 0, lane)` without the writer; patch 0011 had added the parameter as `int writer = 0` and passed it at the other three call sites, and the default hid this one. The same kernel rotates Q with the writer's rotation (`ops.cu:351`). Every read longer than 16 tokens uses this path (`kChunkRead`, `session.cpp:666`), which includes the wikitext chunks and the 32K teacher-forced prefill; decode windows (16 tokens or fewer) were consistent.
>
> What this means for the table below:
> - **All r0 and r16 rows are invalid** (`mse+r16`, `mse+r0`, `legacy+r0`, `f6+r16`): keys were written with r128 while queries were rotated with r0 or r16, so the logits were scrambled. They say nothing about rotation. This agrees with finding 1 below, which had suspected a bug.
> - **The `f6` and `mse` rows (r128) are provisional.** Their prompt rows were written with the legacy scale rule and only the decode-window rows used the variant. That explains why they moved KLD by only a few percent. **The pass of `f6` on G4 (256K TF KLD 0.00956 against 0.01002) is not established**, and the recommendation to make `f6` the default is withdrawn until the re-run.
> - The `legacy` row and the fp8 row are unaffected: writer 0 is what the prompt path wrote.
> - How the quality harness splits rows between the prompt path and decode windows was not read, so the size of the effect on the f6 and mse rows is unknown.
>
> Fix: patch 0012 passes `a.writer` at that call, removes the default of the `writer` parameter (an omitted argument no longer compiles; checked on the host: with only the default removed, the build stops at `ops.cu(315)`), and adds `check_prepare_paths` to `inkling2_kv_nvfp4_parity`, which runs `attn_prepare` and `decode_prepare` for each mode. Built and `ctest -L cpu` only, not run on a GPU. Re-run steps: `nvfp4-accuracy-run-plan.md`, section "Re-run after patch 0012". No new numbers are given here.

Build `basalt-nvfp4kv-writer` / `-tests` and `-kvdump`, `BASALT_NVFP4_READER=d1`. Parity: `--all-writers --extended` exit 0, all `mismatches=0`; default run hash-equal to d1. Dump: 32,769-token coding prompt, 1,078,186,205 bytes in `/home/celes/inkling-evidence/nvfp4-accuracy/dump32k` (host only; not in git). The offline CPU evaluation is still running on the host.

Wikitext KLD (100 x 512) and teacher-forced KLD of NVFP4 against fp8 at depth:

| Writer | wiki KLD | wiki top-1 | TF KLD 32K | 128K | 256K | G4 |
|---|---:|---:|---:|---:|---:|---|
| legacy (shipped) | 0.00665 | 96.43% | 0.00636 | 0.00509 | 0.01002 | fail by 0.00002 |
| f6 | 0.00643 | 96.46% | 0.00623 | 0.00528 | 0.00956 | pass |
| mse | 0.00640 | 96.47% | 0.00663 | 0.00546 | 0.01022 | fail |
| mse+r16 | 0.20619 | 82.63% | 0.569 | 0.710 | 0.561 | fail |
| mse+r0 | 0.24040 | 81.34% | | | | |
| legacy+r0 | 0.24101 | 81.11% | | | | |
| f6+r16 | 0.20900 | 82.48% | | | | |
| fp8 reference | 0.00431 | 97.05% | 0 | 0 | 0 | |

Findings:
1. On the GPU, the r0 (no rotation) and r16 modes raise KLD 30x to about 0.2 and drop top-1 to 81 to 83%. **This is probably a bug in those modes, not a property of the keys**: the offline evaluation of the real dump (below) finds legacy+r0 and legacy+r16 within 10% of legacy. A likely cause is that the writer stops (or changes) the K rotation while Q is still rotated with the 128-point transform. Unresolved; do not use r0/r16 results as evidence about rotation.
2. Scale selection gives only small gains. `f6` lowers wikitext KLD by 3% and 256K teacher-forced KLD by 5% (0.01002 to 0.00956), enough to pass G4. `mse` helps short context and hurts long context.
3. Neither closes the gap to fp8 (0.00431). The remaining error needs either more bits where they matter (the offline report will rank k8v4, sidecar and fp16-scale formats on the real dump) or a rotation of V as well.
Recommendation (withdrawn, see the correction above; was pending the offline report): make `f6` the NVFP4 writer default (it is free in bytes and speed and passes G4).

## Offline evaluation of the real 32K dump (`results/2026-11-28-nvfp4-writer/offline/report.md`)
CPU tool on 32,768 positions of a coding prompt, 8 full-attention visits, 63 sampled query positions x 24 heads. Reference fp16. Median over samples; the output gate is omitted.

| Format | Bytes per position per head (K+V) | rel. output error | logit KL | gain vs legacy |
|---|---:|---:|---:|---:|
| fp8 | 256 | 0.0183 | 0.00265 | 3.81x |
| **k8v4** (fp8 K, NVFP4 V) | 208 | 0.0356 | **0.00265** | 1.95x |
| mse+r16 | 160 | 0.0567 | 0.0243 | 1.23x |
| mse | 160 | 0.0571 | 0.0245 | 1.22x |
| f6 | 160 | 0.0621 | 0.0304 | 1.12x |
| sidecar4 | 160 | 0.0625 | 0.0320 | 1.11x |
| legacy+r0 | 160 | 0.0639 | 0.0326 | 1.09x |
| fp16scale | 160 | 0.0687 | 0.0370 | 1.01x |
| legacy (shipped) | 160 | 0.0695 | 0.0384 | 1.00x |
| legacy+v128 / +v16 (rotate V) | 160 | 0.0699 / 0.0701 | 0.0384 | 0.99x |

Findings:
- **Keys carry the logit error.** k8v4 has the same logit KL as fp8 (V does not enter the scores). Its remaining output error comes from V. Key precision is what NVFP4 loses; Granite found the same for contradiction detection.
- Scale tweaks within 160 B give 10 to 23%. Rotating V gives nothing.
- Visit 7 (the last full visit) has about 1.6x the error of the others in every format.
- The offline ranking of `mse` above `f6` does not hold on the GPU at long context (`mse` 256K teacher-forced KLD 0.01022 vs `f6` 0.00956). The GPU is the reference.

Capacity per format (estimate from the 10,248 MiB pool measured with the official pack): fp8 524K positions, k8v4 about 645K (13 KiB/position), NVFP4 747K. With the IQ3_S pack's 16,842 MiB pool: k8v4 about 1.33M.
