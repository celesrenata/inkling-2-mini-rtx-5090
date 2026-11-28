# Decode glue-kernel fusion (BASALT_INK_FUSE)

**Nothing in this document ran on a GPU.** No kernel described here was executed. The build ran on the host CPU only (nix build, `ctest -L cpu`), and the GPU parity test was compiled and never run. Every performance figure is either quoted from `docs/profile.md` (with its source) or marked ESTIMATE with its arithmetic. The only numbers about the new kernel that are not estimates are the register counts from the build (section 7).

> **Update (patches 0202, 0203).** `BASALT_INK_FUSE` is now a bit mask (1 combine v2, 2 controller chain fusion, 4 ring-window combine in the attention kernel tail). Sections 10 to 18 below cover the two new bits. The text above and the "GPU result, 2026-11-28" section describe patch 0201 only and are kept as written. **Nothing about bits 2 and 4 ran on a GPU** (section 18).

Patch: `patches-fuse/0201-inkling2-BASALT_INK_FUSE-decode-combine-v2-bit-ident.patch`, applied after `patches/0001..0006` on the pin `6035661e`. Flake attrs: `basalt-fuse`, `basalt-fuse-tests` (`nix/fuse.nix`). GPU plan: `decode-fusion-run-plan.md`.

## 1. Scope and baseline (quoted, not re-derived)

Goal: cut the cost of the per-visit glue kernels of an Inkling 2 Mini decode window, with bit-identical output, selectable by `BASALT_INK_FUSE` (patch 0201: 0/1; later bits in Part 2; default 0).

Baseline, from `docs/profile.md` (evidence: `results/2026-11-28-nsys/kern-32768_cuda_gpu_kern_sum.csv`, `kern-262144_cuda_gpu_kern_sum.csv`, `run-*.txt`; `results/2026-11-28-ncu-decode/ncu-attn_combine_kernel-32k.txt`, `-262k.txt`). Build `basalt-nvfp4kv-readerD1`, `BASALT_NVFP4_READER=d1`, `--kv nvfp4`, random-token prompt, single runs, 8 verify rows per window:

| Item | Value | Source |
|---|---|---|
| Verify window at 32,768 | 9.43 ms | profile.md |
| Verify window at 262,144 | 12.09 ms | profile.md |
| Attention glue per window at 32K | about 2.5 ms: `attn_combine` 0.9, `prepare` 0.7, `mix_norm` 0.7, `post_attn` 0.5, `ctrl_up_rows` 0.4 | profile.md |
| Glue kernel length | 9 to 19 us each, about 48 runs per window | profile.md |
| `attn_combine_kernel` under ncu (32K) | 7.3 to 10.5 us, grid 768, DRAM 14 to 36% of peak, SM 3 to 5%, 78 registers | profile.md ncu table |
| `attn_combine_kernel` total at 262K | 537,483,060 ns over 255 windows, about 2.1 ms per window | `kern-262144_cuda_gpu_kern_sum.csv` (row total divided by the window count in profile.md; the 2.1 figure is this division) |

profile.md's reading: `attn_combine` is a latency-bound small kernel whose cost is launch and dependency overhead.

## 2. Launch sequence of one visit and the dependency of each adjacent pair

Order in `session.cpp` `run_layer` (verify window, 8 rows, KV fp8 window rings plus nvfp4 full layers):

`mix_norm` → controllers (`ctrl_down`, `ctrl_up_rows`, `ctrl_blend`) → q8 projections (library `native_q8` mmvq) → `prepare` → attention (`attn_mma_kernel` for rings, `attn_nvfp4_d_kernel` for full layers) → `attn_combine` → q8 output projection (mmvq) → `post_attn` → controllers → router → experts.

Every glue kernel is launched with `bk::launch_pdl`, stages its weights, calls `bk::pdl_wait()`, then `bk::pdl_launch_dependents()` immediately (`glue.cu`, `attn.cu`, `attn_nvfp4_d.cu`). Programmatic dependent launch early issue is therefore already in the pin. The read-ahead CTA of `mix_norm` exits before the wait.

| Adjacent pair | Verdict | Dependency |
|---|---|---|
| `attn_combine` → `post_attn` | not mergeable | the q8 output projection (mmvq reading the combine's Q8_1 output) runs between them |
| `attn_combine` into the attention epilogue | not built | see 4a |
| `prepare` → attention | not built | see 4b |
| `ctrl_up_rows` → `ctrl_blend` | not built | see 4c |
| `ctrl_down` → `ctrl_up_rows` | not mergeable | every up CTA needs all down outputs (all-to-all) |
| `post_attn` → `router_logits` | not built | see 4d |
| `mix_norm`, `prepare`, `post_attn` alone | unchanged | already stage weights before the wait and trigger dependents at once |

Almost every adjacent pair has a cross-CTA dependency or a GEMM between them. A single-launch merge would need a grid-wide barrier or a last-arriving CTA that does the second kernel's work serially. That is why the only change built is a faster combine.

## 3. What `BASALT_INK_FUSE=1` changes: combine v2

`attn_combine_v2_kernel` (file `kernels/fuse_combine.cuh`, included from `attn.cu` after `attn_combine_kernel`; the launch line goes through `launch_combine`). Grid (rows, kHeads) with 128 threads: one CTA per (row, head); warp `wb` handles channel block `wb`, the same channels as v1's `blockIdx.y & 3`. It differs from v1 (`attn_combine_kernel`, `__launch_bounds__(32)`, grid 96 x rows of one-warp CTAs) in scheduling only:

1. The `part_ml` (m, l) pairs are loaded once per CTA into shared memory. v1 loads them four times, once per channel-block warp.
2. The first 16 `part_acc` loads are issued before the max/exp phase and the rest are double-buffered 16 deep. In v1 the acc loads wait behind the ml load, the max and the exp, so the chain is three dependent phases. In v2 it is one memory round trip per 16 splits.
3. One launch of 24 x rows CTAs replaces 96 x rows one-warp CTAs.

The switch is read once into a static (`decode_fuse_mode()`), the same pattern as `nvfp4_reader()`, so a CUDA graph sees one fixed kernel. `decode_fuse_set_mode_for_test` is the test hook. With the switch at 0 the launch is the old kernel on the old grid.

v2 is used only when `mma_z > 0`, that is when `use_mma = !int8` (fp8 rings, fp8 full, nvfp4 full, and also fp16 caches). INT8 and the scalar readers keep v1.

### Bit-exactness argument (output channel c of row r, head h)

- **Split order.** v2 walks i = 0..cnt-1 with the same index map as v1 (window ring `(k0+i)&31`, otherwise `i`; same `cnt` and `splits` formulas). The chain is `ll = fmaf(l_i, f_i, ll)` and `aa = fmaf(acc_i, f_i, aa)` in ascending i. v1 unrolls by 8 or 4 but keeps ascending order and explicit `fmaf`, so the sequence of rounded operations is the same.
- **Max.** `mm` is the max over the same set {t} ∪ {m_i}. A max is exact and independent of order. v2 also uses v1's lane-strided loop and `warp_max`.
- **Arithmetic copied token for token:** `f_i = expf(m_i - mm)`, `ll0 = expf(t - mm)`, `o = aa / ll`, `o *= gmul`, `gmul = 1/(1+expf(-gate))`, and the Q8_1 `amax`, `sum`, `dq`, `q8_1_quant`, `q8_1_ds` code. `attn.cu` includes the new header, so it is the same translation unit and the same flags, and the same instructions are selected for the same expressions. This is an argument from the source, not a disassembly comparison.
- **Inputs.** The partial writers (`attn_mma_kernel`, `attn_nvfp4_d_kernel`, `attn_split_kernel`) are untouched, so `part_ml` and `part_acc` are identical in both modes.
- **Batch invariance.** A row's output depends only on that row's partials, position and gate. v2 has no cross-row term.
- **CUDA graphs.** No host state is read after the first call. There are no device-side counters or flags, so nothing needs resetting between replays.
- **PDL.** v2 reads only constants (position, gate, written two kernels earlier, as v1 already reads them) before `pdl_wait()`, then calls `pdl_launch_dependents()`, as v1 does.

The argument is not a measurement. `inkling2_decode_fuse_parity` (gpu label, built, never run) is what checks it: `decode-fusion-run-plan.md` step 1.

## 4. Considered and not built

a. **Combine into the attention epilogue (last-arriving CTA).** A (tile, kv head) group has up to 8 rows x 3 heads x 4 channel blocks of merges, each up to 64 dependent L2 loads. One CTA of 4 warps would run about 24 merges serially. ESTIMATE: more than 10 us per group, against the 7.3 to 10.5 us the whole combine takes today across 768 CTAs (ncu, profile.md). Spin-wait variants need all z CTAs co-resident, and the grid (512 CTAs against 340 to 510 slots; the 340 to 510 resident-slot range is an ESTIMATE from the plan, not measured) does not guarantee that.

b. **`prepare` into attention.** CTAs read K/V cells of other rows of the window, written by other `prepare` CTAs. The existing `attn_fused_kernel` solves this with 8-CTA clusters, but only for INT8 KV and rows <= 3: the `attention_window` gate is `!a.int8 || rows > kFusedRows`, so it is not used for 8 rows or for fp8/nvfp4.

c. **`ctrl_up_rows` + `ctrl_blend`.** Blend needs complete rows. A last-arriver would run up to 8 rows of 768-thread norms serially in one block. ESTIMATE: about 12 us, against about 4 us for the separate launch (both guesses, unmeasured; profile.md gives `ctrl_up_rows` 0.4 ms per window for all its calls).

d. **`post_attn` + `router_logits`.** The router is a shared kernel and is not a listed glue kernel. Its reduction order would have to be copied bit for bit, which puts exactness at risk for no demonstrated gain.

e. **PDL early issue.** Already present (section 2). Nothing to add.

## 5. PR #730

The pin already contains the "1-warp combine" of upstream PR #730: `attn_combine_kernel` is `__launch_bounds__(32)`, one warp per (row, head, 32 channels). `docs/upstream-review.md` lists #730 as MERGED 2026-11-25. The page `https://github.com/jesdga95/basalt/pull/730` is a downstream fork's merge text that cites upstream #730. It is therefore not a closed idea to revive; v2 is the next step beyond it (fewer redundant loads, a shorter dependency chain).

## 6. Estimated gain (ESTIMATE, unmeasured)

32K: combine is 0.9 ms of the 9.43 ms window (profile.md). Removing three redundant `part_ml` loads and replacing about three dependent memory phases by one per 16 splits might take a fifth to a third off the combine. Arithmetic: 0.9 ms x 0.2 = 0.18 ms and 0.9 ms x 0.33 = 0.30 ms, so about 0.2 to 0.3 ms, which is 0.18/9.43 = 1.9% to 0.30/9.43 = 3.2% of the window. The fraction is a guess.

262K: combine is about 2.1 ms per window (section 1). The same fraction would give 0.42 to 0.70 ms, but this is an upper reading. The `part_acc` traffic (rows x heads x 64 splits x 128 x 4 B = 8 x 24 x 64 x 128 x 4 B = 6.3 MB per full visit; the 24 heads are the v2 grid's second dimension) is read in both versions, and at an assumed 1.5 to 2 TB/s that is about 3 to 4 us per full visit. So the gain at 262K is bounded by how much of the 44 us average per call (2.1 ms over about 48 calls, ESTIMATE from 11,664 calls at 32K / 242 windows) is latency rather than bytes. No number is claimed.

These are guesses to be replaced by the GPU run (`decode-fusion-run-plan.md` steps 4 and 5). If the run shows less, v1 stays the default. The other 1.6 ms of the 2.5 ms glue budget at 32K is not addressed by this change.

## 7. Registers (from the FEAT-001 build, `cuobjdump --dump-resource-usage` on the built library; the binary was read, not run)

| Kernel | REG | STACK | SHARED | LOCAL |
|---|---:|---:|---:|---:|
| `attn_combine_kernel` (v1) | 78 | 0 | 1536 | 0 |
| `attn_combine_v2_kernel` | 48 | 0 | 2560 | 0 |

No spills in either. The v1 figure of 78 matches the ncu table in profile.md.

Build results: `.#basalt-fuse` built in 323 s (a first attempt failed after 251 s on a namespace error in `fuse_combine.cuh`, then fixed), `.#basalt-fuse-tests` in 478 s with `ctest -L cpu` at 100% (93 tests) in checkPhase. `patches/0001..0006` plus 0201 apply in order on a pristine copy of the pin. Host builds ran with `nice`/`ionice`, `--builders ""`, one at a time, while other workflows were building, so the build times are not comparable measurements.

Deviations from the brief, recorded by FEAT-001: `fuse_combine.cuh` closes the anonymous namespace around `decode_fuse_mode()` and `decode_fuse_set_mode_for_test` (the test needs external linkage) and reopens it. A 1024-key window ring spans at most 17 splits, so the 32-split ring case in the brief cannot occur; the test covers 1, 2, 3 and 17 live splits.

## 8. Conflict surface with other workflows

`attn.cu` is also touched by the nvfp4-accuracy workflow (store paths in `prep.cuh`, `glue.cu`, `ops.cu`, `attn.cu`). The patch edits `attn.cu` in two small hunks (one include, one launch line); everything else is new files (`fuse_combine.cuh`, `decode_fuse_parity.cu`, `decode_fuse.hpp`) plus 4 lines in `CMakeLists.txt`. `experts.cu` / `expert_tile.cuh` (expert-tune), `attn_prompt.cu` (prefill-fp8) and `patches-iq` are not touched. If main's base moves, regenerate with `git format-patch --start-number 201`.

## 9. Statement

Nothing here ran on a GPU: no kernel launch, no parity run, no profile of v2, no end-to-end generation. All results of this work are build results (compile, cpu tests, register counts). Equality of v2 with v1 on a device and its speed are unknown until `decode-fusion-run-plan.md` is executed.

## GPU result, 2026-11-28 (`results/2026-11-28-decode-fuse/`)
Build `basalt-fuse` / `-tests`, `BASALT_NVFP4_READER=d1`, `--kv nvfp4`.

Correctness: `inkling2_decode_fuse_parity` prints `decode fuse parity: ok` (all cases `equal=1`, hash0 = hash1). `inkling2_kv_nvfp4_parity --extended` and `inkling2_kernels_parity` exit 0 in both modes, with identical `hash=` fields. Greedy generation at 32K and 262K gives identical token streams in mode 0 and mode 1.

Speed (nsys, 3 runs per mode, 256 new tokens):

| Depth | mode | attn_combine total (ms) | verify ms per window |
|---:|---|---|---|
| 32,768 | 0 (v1) | 222.9 / 222.9 / 216.9 | 9.48 / 9.50 / 9.50 |
| 32,768 | 1 (v2) | 231.5 / 227.7 / 228.8 | 9.52 / 9.52 / 9.51 |
| 262,144 | 0 (v1) | 542.2 / 540.9 / 535.5 | 12.19 / 12.07 / 12.02 |
| 262,144 | 1 (v2) | 543.6 / 545.7 / 549.1 | 12.11 / 12.10 / 12.06 |

Fixtures (`basalt-bench -t conv,struct,prose --seed 1`, one run each): mode 0 conv 305 / struct 762 / prose 269; mode 1 306 / 756 / 267.

Conclusion: combine v2 (48 registers instead of 78) is bit-exact but 2 to 4% slower as a kernel and does not change the window. The kernel's cost is launch and dependency latency, which a leaner combine does not remove. This patch delivered only the combine rewrite, not the cross-kernel fusion the task called for (merging combine, post_attn, mix_norm and prepare into fewer launches). That fusion is still open and is the only form likely to recover the measured ~2.5 ms of per-visit glue. Mode 1 stays off.

# Part 2: cross-kernel fusion (BASALT_INK_FUSE bits 2 and 4, patches 0202 and 0203)
Line numbers below are in the tree `basalt-fuse` builds (`patches/0001..0006` plus `patches-fuse/0201..0203` on the pin `6035661e`), read from the pin copy's branch `fuse2` (commit 40c27e25). Where a line comes from the plan (written against the 0201 tree) and was not re-read, it is marked `~`: after 0202 and 0203 `glue.cu` and `attn.cu` lines moved by up to about 30 lines. Function names are exact.
## 10. Visit kernel map
Geometry (`walk.cpp:6-34`, line approximate): a prelude block of 6 layers, a loop of two blocks (12 layers) run `loop_passes` times, a coda block of 6 layers. nsys counts give 48 visits per window: `attn_combine` 11,664 calls / 242 windows = 48.2 (`results/2026-11-28-nsys/kern-32768_cuda_gpu_kern_sum.csv`). 48 = 6 + 12 x 3 + 6, so **`loop_passes` = 3 is inferred from the counts, not read from the pack**. Pass 0 has no messages (`walk.cpp` `Step::msgs`, `~`:23-27); passes 1 and 2 do. Per window: 24 visits without messages (prelude 6, pass 0 12, coda 6) and 24 with. Window rings: 40 per window (`attn_mma_kernel<true,32,64,false,0>`, 9,680 calls / 242). Full visits: 8 per window (`attn_nvfp4_d_kernel`, 1,936 / 242). Host driver: `session.cpp` `visits_and_head` (:1848) holds `bk::PdlScope pdl(true)` (:1849) and calls `run_layer` (:1389) per visit.
### 10a. Visit without messages: prelude, prelude-of-pass 0, coda (all inside `run_layer`)
Prelude, core and coda counts: the prelude and the coda are 6 visits each and pass 0 of the loop is 12 visits, so 6 + 12 + 6 = 24 visits per window run this chain. The 24 visits of passes 1 and 2 (12 each) add the controller kernels of 10b.
| # | Kernel | Launch site | Definition | Grid x block | Dependency to the next |
|---|---|---|---|---|---|
| 1 | `mix_norm_kernel` (+1 read-ahead CTA that exits before the wait) | session.cpp:1423/1427 -> `mix_norm` glue.cu:871 | glue.cu:257 | (rows+1, n_in) x 768; n_in = 1 (window ring) or 3 (full: q, k, v norms) | row r -> library mmvq GEMM |
| 2 | `native_q8_planes_mmvq(_segments)` (library) | session.cpp:1445 / 1460 | `src/kernels` | | all outputs of a row |
| 3 | `prepare_kernel` | session.cpp (`decode_prepare`) -> glue.cu:922 | glue.cu:754 | (rows, 8 kv heads) x 128 | writes K/V cache cells other attention CTAs read: cross-CTA |
| 4 | ring `attn_mma_kernel<true,BM,64>` (attn.cu:1116 kernel, :463 body) / full `attn_nvfp4_d_kernel` (attn_nvfp4_d.cu:57, launched :352) | attn.cu `launch_attention_decode` (~:2273-2400) | | (tiles, 8, mma_z) x 128; ring mma_z = 32 (`kWindowMmaSplits` attn.cu:48), full up to 64 (`kMaxSplits` :47) | the merge needs every split of a (row, head): cross-CTA |
| 5 | `attn_combine_kernel` (v1, attn.cu:1544) / `attn_combine_v2_kernel` (bit 1, fuse_combine.cuh:32) / merged into 4 (bit 4, section 12) | `launch_combine` (fuse_combine.cuh:~36-41) | | v1 (rows, 96) x 32; v2 (rows, 24) x 128 | out projection is a GEMM |
| 6 | `native_q8_planes_mmvq` out projection | session.cpp:1541 | library | | |
| 7 | `post_attn_kernel` | session.cpp:1570 -> glue.cu:930 | glue.cu:789 | (rows) x 768 | next consumer (router) is a library kernel |
| 8 | `router_logits_2304_kernel` (library `src/kernels/cuda/router.cu`, launched ~:415/420) | session.cpp:1604 | | | all experts of a row are needed by the select |
| 9 | `router_select_plan_multi_kernel` | session.cpp:1618 | `ops.cu` | | |
| 10 | experts gate_up and down (+ Finish) | session.cpp (~1635-1653) | `experts.cu:27-75`, `expert_tile.cuh:470-492` (`~`) | | Finish is already the ticketed tail of the last-arriving down CTA |
Side-stream kernels, off the critical chain: `expert_prefetch` (session.cpp:1482 and ~:1536), `expert_read_ahead` (:1548), the second router (~:1608).
Short convolutions (`kConv` = 4 taps; rows of the window read from the window, older ones from a ring of `kConvRing` = 19 positions; each row writes its own ring slot): K and V conv in `prepare_kernel` (`prep::kv_row`, prep.cuh), attention-output conv in `post_attn_kernel` (`a_ring`), MLP-output conv in `Finish::finish` (experts.cu, `m_ring`). The per-row order is stated in `kernels.hpp` (`~`:272-277). No fusion here touches them.
Attention residual mixing: `mix_rows` (glue.cu:115) scores the finished blocks plus the layer partial against the layer query, softmax over at most `kMaxMix` = 6 states, weighted sum of the RMS-normed states. Callers: `mix_norm_kernel` (glue.cu:290, visit input), `post_attn_kernel` (:851, MLP input), the per-pass message mix (session.cpp:1873) and the head (:1905). Its reduction order is untouched.
### 10b. Visit with messages (passes 1 and 2)
| # | Kernel | Launch | Definition | Grid x block | Dependency |
|---|---|---|---|---|---|
| 0a | per-pass message mix `mix_norm_kernel` (`mix_out`, `core * kStreams` = 48 outputs), once per pass | session.cpp:1873 | glue.cu:257 | (rows, 48) x 768 | row-local |
| 1' | `mix_norm_kernel` with `mix_out` replaces row 1 above | session.cpp:1423-1427 | glue.cu:257 | (rows, n_in) x 768 | row (r, s) -> down |
| 1b | `ctrl_down_kernel<O,RMAX>` (rows 1-2: <1,2>, 3-4: <4,4>, 5-8: <2,8>, 9-16: <2,16>) | session.cpp:1440 -> glue.cu:907-910 | glue.cu:421 (body :327) | (rank/O, streams, z) x 256; rank 64, 8 rows: 32 x 3 | **all-to-all**: every up CTA needs all 64 hid values of a row |
| 1c | `ctrl_up_rows_kernel<64>` | glue.cu:912 | glue.cu:731 (body :671) | (72, streams, z) x 256 | **all-to-all**: blend needs all 72 CTAs' channels of a row |
| 1d | `ctrl_blend_kernel` | glue.cu:915 | glue.cu:736 | (rows, streams) x 768 | row -> RMS norm -> Q8_1 `xq_[s]` (stream 0 also `norm_out`) |
| 7b | after `post_attn` (with `mix_out`): the same three kernels, 1 stream, `xh` output | session.cpp:1585 | | (32,1,1), (72,1,1), (rows,1) | same |
Counts per window (nsys, `kern-32768_cuda_gpu_kern_sum.csv` / 242): `ctrl_down` 11,616 = 48, `ctrl_up_rows` 11,664 = 48, `ctrl_blend` 11,664 = 48 (24 message visits x 2 calls). Average ns per call from the same CSV: down 8,046, up 9,193, blend 5,479. Sum 22.7 us, x 48 = 1.09 ms. **These nsys durations include time a PDL-overlapped kernel spends in `pdl_wait` behind its predecessor** (section 16), so they overstate the cost. The standalone figure is ncu (combine 7.3 to 10.5 us, `profile.md`).
### 10c. Window ring against full visits
Same chain. Ring visits: `n_in` = 1; one `y_` projection when there are no messages (session.cpp:1445); `a.window` = 1024; at most 17 live splits of 64 keys; CTAs for dead splits return without writing partials; the ring is fp8 even under `--kv nvfp4`. Full visits: `n_in` = 3, a three-segment projection (:1460), an NVFP4 cache, up to 64 splits, `attn_nvfp4_d_kernel`, a `defer_guess` prefetch after attention at >= 16K keys.
## 11. Mechanisms that already hide part of the gap
- **CUDA graphs per window shape**: `graphs_` (session.cpp:2070), capture and replay at ~:1753-1792 (`core::CapturedGraph`). Removes host launch cost. The GPU-side node-to-node latency remains.
- **PDL**: `bk::PdlScope pdl(true)` (session.cpp:1849) and `bk::launch_pdl` (`include/basalt/kernels/pdl.hpp`). Each glue kernel stages constant weights before `bk::pdl_wait()` and calls `bk::pdl_launch_dependents()` right after it. The next kernel's CTAs are resident with weights in registers when the predecessor ends. `pdl_wait()` returns only when the whole predecessor grid is complete, so PDL hides launch and weight-load latency, not the dependent chain (first activation load, reduction, store). That residue is what fusion can still attack.
- **Side streams**: expert prefetch, read-ahead, guess router.
- **L2 read-ahead CTA** in `mix_norm_kernel` (`kv_read_ahead`, glue.cu:228, called at :260).
- **Already fused upstream**: MoE finish into the down kernel (ticket, `expert_tile.cuh`); `router_select_plan`; `attn_fused_kernel` (attn.cu:1672, a cluster kernel merging prepare, split and merge) but only for INT8 KV and rows <= `kFusedRows` = 3 (attn.cu:1659), so not for fp8/nvfp4 or 8-row windows.
- **Precedent for cross-CTA spin waits**: `include/basalt/kernels/wait_abort.hpp`, `src/models/qwen4exp/kernels/attn_chain_bound.cuh` (`~`), and the expert tickets. Inkling has no abort-word plumbing, so bit 2 uses a bounded wait that ends in `__trap()`.
## 12. Why 0201 did not help, and what 0202 and 0203 change
0201 rewrote the combine kernel (48 registers against 78, same bits). The GPU run of 2026-11-28 (section "GPU result" above) shows it bit-exact, 2 to 4% slower as a kernel and with an unchanged window. A leaner kernel does not shorten what the combine costs: a launch, the wait behind the attention grid, one dependent L2 round trip, a drain. Only removing the kernel boundary removes those. The boundaries that can go without changing any reduction order are two.
- **Bit 2, patch 0202: `ctrl_fused_kernel<O,RMAX>`** (fuse_ctrl.cuh:130; launcher `controllers_fused` :163; branch in `controllers()`, glue.cu:881). `ctrl_down` + `ctrl_up_rows` + `ctrl_blend` run as one launch of 256-thread CTAs. 1-D grid G = streams x (Nd + 72) + streams x rows with Nd = 64/O. A CTA draws a ticket (`atomicAdd` on `tk[0]`, thread 0) and takes the role from it: down roles first, then up, then blend. A waiting role waits only for roles with a smaller ticket, which were scheduled before it, so there is no deadlock even when G exceeds the resident CTAs. The role bodies are the old kernels' bodies as `__device__ __forceinline__` templates (`ctrl_down_body` glue.cu:327, `ctrl_up_rows_body` :671) that the old `__global__` kernels now call with `NoHook`; the blend role is `ctrl_blend_body` + `norm_out3` (fuse_ctrl.cuh:71), `norm_out` run over three logical warps (the old blend kernel is 768 threads, the fused CTA 256). Producer-to-consumer order: down CTAs `red.release.gpu` a per-stream counter, up CTAs spin on it with an acquire load, up CTAs release a second counter, blend CTAs spin on that. Counters: 2 sets x 16 words (`kCtrlCounterWords` = 32, `CtrlArgs::tk_set`; set 0 for the pre-attention 3-stream call, set 1 for the post-attention call, session.cpp:1584) at the tail of the controller scratch, zeroed at allocation (session.cpp:194), reset by the last CTA to finish. The wait gives up after `kSpinPolls` = 2^22 polls with `__nanosleep(64)` (fuse_ctrl.cuh:23, :48), about 0.27 s (ESTIMATE: 2^22 x 64 ns = 0.27 s, ignoring poll time). Used when `rank == 64`, rows <= 16 (`kDecodeRows`), streams <= 4; otherwise the old three kernels. Removes 2 launches per controller call, 96 per window.
- **Bit 4, patch 0203: window-ring combine in the `attn_mma_kernel` tail.** `attn_mma_kernel` is now `attn_mma_body` (attn.cu:463, the old text) plus a kernel (:1116) that calls the body and, for `TAIL`, `attn_mma_tail` (:1094). Because the body's `return`s leave only the body, every CTA reaches the tail once. The tail does fence, `__syncthreads`, then threads i < rows x 3 `atomicAdd` a per-(row, head) counter in a tick area at the start of the attention scratch (`kAttnTickWords` in `kernels.hpp`, `kTickWords` = 384 words in fuse_merge.cuh:9, zeroed at allocation, session.cpp:201). The CTA whose arrival makes the count a multiple of `gridDim.z` (32) runs `combine_rh` (fuse_merge.cuh:20) for that (row, head). `combine_rh` is the body of `attn_combine_v2_kernel`, shared with it, so bit 4 equals bit 1 equals bit 0 by construction. No spin wait; counters are monotonic modulo 32 and need no reset. Removes the combine launch of window rings, 40 per window.
**Observed after the build (CPU only)** 
| Item | Result |
|---|---|
| `ctrl_fused_kernel` registers (0202, `cuobjdump --dump-resource-usage`) | <1,2> 96; <4,4> 167; <2,8> 167; <2,16> 176; STACK 0, LOCAL 0; shared 5,360 / 6,256 / 6,256 / 7,280 B |
| old controller kernels, 0202 (0201 identical) | `ctrl_down` <1,2> 58, <4,4> 142, <2,8> 136, <2,16> 166; `ctrl_up_rows<64>` 98; `ctrl_blend` 34; `ctrl_down_wide<8,16>` 255 (STACK 304) |
| `attn_mma_kernel` non-TAIL, 0203 against 0202 | all 19 instantiations: identical REG, STACK, SHARED, LOCAL |
| new TAIL instantiations (fp8, KH 64, RD 0) | <true,16,64,false,0,true> REG 135, shared 30,032; <true,32,64,false,0,true> REG 151, shared 40,096; STACK 0, LOCAL 0 (the non-TAIL counterparts: 135 / 28,480 and 151 / 38,528) |
| `attn_combine_v2_kernel` | REG 48, shared 2,560, unchanged |
SASS comparison, mode-0 kernels, before against after (`cuobjdump -sass` per function, address comments stripped, the kernel-parameter offset of `rows_all` normalised because `CtrlArgs` grew by `tk_set`):
- 0202: `ctrl_blend_kernel`, `ctrl_up_rows_kernel<64>`, `ctrl_down_wide_kernel<8,16>`: identical. `ctrl_down_kernel<1,2>, <4,4>, <2,8>, <2,16>`: one instruction each differs, the AND mask of the shared-memory address of `part[w]` (`w < 8` against `w < 32`), which is the same address for `threadIdx.x < 256` (the kernels' `__launch_bounds__`). A plain refactor changed registers (`<2,8>` 136 -> 145, up_rows 98 -> 84) until `BODY_RANGES` (`__builtin_assume` of the thread and block ranges, glue.cu:321) restored nvcc's range knowledge.
- 0203: **not identical** for the 19 non-TAIL `attn_mma_kernel` instantiations (instruction counts differ by -8 to +40 lines, e.g. `<false,32,64,false,0>` 1,760 -> 1,800; setup load order differs) and for `attn_combine_v2_kernel` (same 1,200 lines, different `gmul` load and predicate allocation). Resource usage is unchanged. Mode 0 bit-identity here rests on the same source arithmetic in the same order, not on identical SASS. This is a deviation from the plan's "compile as before".
Occupancy (arithmetic from the counts, not measured): 167 registers x 256 threads = 42,752, about 65% of the 65,536 registers of an SM, so one fused CTA per SM for 3 to 16 rows (the plan assumed about 2). G for the 8-row, 3-stream call = 3 x (32 + 72 + 8) = 336 CTAs against the 170 SMs of an RTX 5090 (spec figure, not measured): about 2 waves. Correctness relies on the ticket order; whether this costs speed is open.
## 13. Candidate table (all ESTIMATE, unmeasured)
Method: a saving of 1 to 3 us per removed kernel boundary. Basis: ncu runs `attn_combine` standalone in 7.3 to 10.5 us with SM 3 to 5% (`profile.md`), mostly launch ramp, one dependent L2 round trip and drain; a fused version replaces the boundary with one atomic or flag round trip of about 1 us. The 1 to 3 us range is a guess. Window = 9.43 ms at 32K (`profile.md`).
| Pair | Dependency | Removed per window | ESTIMATE saving | Verdict |
|---|---|---:|---|---|
| `ctrl_down` -> `ctrl_up_rows` -> `ctrl_blend` (bit 2) | all-to-all twice | 96 (144 launches -> 48) | 96 x 1 to 3 us = 96 to 288 us = 0.10 to 0.29 ms, 1.0 to 3.1% of 9.43 ms | built |
| window `attn_combine` into `attn_mma_kernel` tail (bit 4) | cross-CTA, last arriver, no spin | 40 | 40 x 1 to 3 us = 40 to 120 us = 0.04 to 0.12 ms, 0.4 to 1.3% | built |
| both | | 136 | 0.136 to 0.408 ms, 1.4 to 4.3% | |
Upper bound note: if all 144 controller launches vanished at no cost, the saving would be bounded by their standalone time, well under the 1.09 ms nsys sum (which includes PDL wait). Either mode can be slower (flag round trip, one CTA per SM, a serial tail); the sign is not claimed.
## 14. Considered and rejected
| Pair | Reason |
|---|---|
| `attn_combine` -> `post_attn` | the out-projection GEMM runs between them (impossible) |
| `prepare` -> attention | other CTAs read K/V cells and Q this group writes (the `attn_fused_kernel` gate, `!a.int8 \|\| rows > kFusedRows`); recomputing the K/V conv in each attention CTA costs up to 8 serial rows |
| `mix_norm(mix_out)` -> `ctrl_down` (24 per window) | a down CTA needs the whole row; per-row ownership would read about 590 KB of down weights per row CTA (64 outputs x 4,608 bf16 values: 64 x 4,608 x 2 B = 590 KB), 8x the L2 traffic, and `mix_rows` needs 768 threads where the fused controller CTA has 256 |
| `post_attn` -> controller (1 stream, 24 per window) | same |
| `post_attn` -> `router_logits` -> select | library router with its own reduction order; all 128 experts per row; exactness risk, shared kernel, no gain claimed |
| MoE Finish -> next `mix_norm` | Finish is the ticketed tail of the library down kernel per channel chunk; mix needs the whole row |
| persistent per-visit kernel | library mmvq and expert kernels sit in the chain; one grid of 768-thread CTAs is capped at 85 registers (65,536 / 768 = 85) and `ctrl_up_rows_kernel` holds 64 weight words + 32 accumulators in registers; 15 grid-wide waits |
| combine in the tail of full-attention visits | z up to 64 and the last arriver would serialise up to 24 merges at 262K |
Bit 4 deviations from the plan, recorded by FEAT-002: (1) the tail runs only when `out == nullptr` (the `attention_window` call; the kernel has no out pointer), so calls with an fp32 `out` keep the separate combine at bit 4; (2) the nvfp4 ring never takes the tail (only the fp8, KH 64, RD 0 kernels are instantiated with TAIL); (3) `combine_rh<LDCG,PDL>` has a PDL flag and, in the standalone form, loads `gmul` itself before `pdl_wait`; (4) the tail conditions are those at attn.cu:~2362; (5) `attn_mma_body` takes `const AttnArgs&` (a by-value copy gave STACK 3,464).
## 15. Invariants (every one is inherited from a shared body)
- **down**: per-lane products in `it, b, j` order, `kIn` = 9 batches, `fmaf(w1, x.y, fmaf(w0, x.x, dot))`, `warp_sum` xor tree, then `dd += part[k][..]` over k = 0..3, result `dd * rsqrtf(sd/2304 + 1e-6) + dm * rsqrtf(sm/2304 + 1e-6)`; every `<O,RMAX>` gives the same bits (comment above `ctrl_down_kernel`).
- **up**: 8 part chains, tree `((0+1)+(2+3))+((4+5)+(6+7))`, `tanh.approx.f32`, `(1 - f) * dest + g * msg`.
- **blend**: Q8_1 quantization through `q8_store3`, `q8_1_finite(amax/127)`, `q8_1_quant`, `q8_1_ds`; amax by `fmaxf` tree (order independent); sum by the `b4`-selected `warp_totals` butterfly; `red[]` summed by thread 0 in logical-warp order 0..23, as in `norm_out`. Review should read `norm_out3` (fuse_ctrl.cuh:71) against `norm_out` (glue.cu:183).
- **combine**: `ll = fmaf(l_i, f_i, ll)` and `aa = fmaf(acc_i, f_i, aa)` in ascending split order with index `(k0+i) & 31` for a ring; `f_i = expf(m_i - mm)`; `o = aa / ll`; `o *= gmul`; the same Q8_1 code; max is exact in any order.
- **Batch invariance**: no cross-row term. A row's controller blend reads only its row of `yb`; a row's merge reads only its partials, position and gate.
- **Q8_1 layout**: one 36-byte block per 32 channels; unchanged.
- **Graphs**: no host state is read after the first call. Bit 2 counters self-reset; `tk_set` is baked into the node. Bit 4 counters are monotonic modulo `gridDim.z` (32), so windows of different T share them.
- **PDL**: bit 2 draws its ticket before `pdl_wait` (the only other writer of that counter is the previous call of the same set, at least 2 kernels earlier, whose dependents launch only after their own wait; plan risk R2, to be checked in review). Bit 4's merge runs after the CTA's own wait.
## 16. Mask semantics and the nsys caveat
`BASALT_INK_FUSE` is parsed once with `strtol` (fuse_combine.cuh:15-21), masked with `1 | 2 | 4`; an unparsable value gives 0 (so `1` still means combine v2). Default 0. Static, read at the first use, so a CUDA graph sees one fixed set of kernels: set it per process. Values: 0 none; 1 combine v2; 2 controller fusion; 4 ring-window combine in the attention tail; sums combine (3, 5, 6, 7). With 4 set, rings use the tail and full visits use the separate combine, which is v2 when bit 1 is also set. Bit 4 without bit 1 equals bit 0 on full visits. Test hook: `decode_fuse_set_mode_for_test(int mask)`.
**nsys caveat.** An nsys kernel duration for a PDL-overlapped kernel starts when its CTAs begin and so includes the time they wait in `pdl_wait` for the predecessor. Summing per-kernel nsys totals therefore overstates what a kernel costs and does not show what fusion saves. The run plan compares the decode window time and, from `cuda_gpu_trace`, kernel-to-kernel gaps.
## 17. Tests built (never run)
`inkling2_decode_fuse_parity` (`kernels/decode_fuse_parity.cu`): attention matrix with masks 1, 4, 5 against 0 including `out == nullptr` window cases (positions 10, 63, 64, 130, 1100, 5000, 40000, T = 1..8, graph replay, row invariance at mask 5) and a T sequence 3, 8, 11, 3, 8 on one scratch; a visit suite with masks 1, 2, 4, 5, 6, 7 against 0 (window positions 10, 64, 1100, 5000, 40000; full depths 63, 64, 1024, 4096, 32768; fp8 and nvfp4; T = 1..8 with messages, T = 8 without; each mask eager inside and outside `PdlScope`; graphs at T = 8 and T = 3 launched 8, 3, 8; a busy-kernel stress for masks 2 and 7 holding sms-2 CTAs for about 200 us, ESTIMATE from 200 x `__nanosleep(1000)`; row invariance at mask 7). Scratch tick memsets were added to `session.cpp`, `kv_nvfp4_parity.cu` (2), `kv_int8_parity.cu` (3) and the parity test, so the existing parity tests run under bits 2 and 4. `ctest -L cpu`: 93 of 93 pass for `basalt-fuse-0202-tests`, `basalt-fuse-0203-tests`; `basalt-fuse-tests` passed 93 of 93 on the second attempt, the first failed 1 of 93 on `pool_native_test` ("603 runs over 9 formats, 2 mismatches"), a CPU expert-pool test that these patches do not touch and that passed in the other builds of the same sources (flaky; the host was running another build).
## 18. Statement
**Nothing in sections 10 to 17 ran on a GPU.** No kernel of bits 2 or 4 was launched, no parity test was run, no profile or generation was made. All results listed are build results on the CPU host (compile, `ctest -L cpu`, `cuobjdump` resource usage and SASS text). The performance figures are ESTIMATEs with their arithmetic (section 13) or quotes with sources (section 10). `loop_passes` = 3 is inferred. Equality of bits 2 and 4 with mode 0 on a device, their speed and the occupancy effect of 167 registers are unknown until `decode-fusion-run-plan.md` is executed.

## GPU result for masks 2, 4, 6 (patches 0202, 0203), 2026-11-28 (`results/2026-11-28-decode-fuse2/`)
Build `basalt-fuse` (0001..0006 + 0201..0203), `BASALT_NVFP4_READER=d1`, `--kv nvfp4`. Host CPU was partly loaded by an offline CPU sweep at nice 19 during the runs.

Correctness: `inkling2_decode_fuse_parity` ok; `inkling2_kv_nvfp4_parity --extended` and `inkling2_kernels_parity` exit 0 in masks 0, 2, 4, 6. Greedy token streams at 32K and 262K are identical in every mask and identical to the pre-patch `basalt-nvfp4kv-readerD1` build. Wikitext KLD identical (0.00665) in masks 0 and 6.

| Depth | mask | verify ms per window (3 runs) | mean | kernel launches per run |
|---:|---|---|---:|---:|
| 32K | pre-patch d1 build | 9.25 (1 run) | | |
| 32K | 0 | 9.46 / 9.44 / 9.34 | 9.41 | 208,734 |
| 32K | 2 (controller chain fused) | 9.54 / 9.56 / 9.42 | 9.51 | 185,406 (-11%) |
| 32K | 4 (ring combine in attention tail) | 11.48 / 11.29 / 11.31 | 11.36 | 199,014 |
| 32K | 6 (2 + 4) | 11.49 / 11.36 / 11.35 | 11.40 | 175,686 (-16%) |
| 262K | 0 | 11.95 / 12.00 / 11.90 | 11.95 | 310,970 |
| 262K | 2 | 12.01 / 12.06 / 11.88 | 11.98 | 286,394 |
| 262K | 4 | 13.96 / 13.83 / 13.85 | 13.88 | 300,730 |
| 262K | 6 | 14.00 / 13.91 / 13.96 | 13.96 | 276,154 |

Fixtures (`-t conv,struct,prose --seed 1`): mask 0 304 / 752 / 271 tok/s, mask 6 283 / 705 / 246.

Conclusion: bit 2 removes 11% of launches and saves no time. Bit 4 makes the window 2 ms (20%) slower: putting the combine in the attention kernel's tail lengthens the attention kernel more than it saves. Under CUDA graph replay with PDL, launch count is not the cost; the small glue kernels' time is dependency latency on the critical path, which fusing them into a longer serial kernel does not shorten. Both bits stay off. Decode-glue fusion is closed as a line of work unless a design removes a dependency (not a launch).
