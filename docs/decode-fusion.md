# Decode glue-kernel fusion (BASALT_INK_FUSE)

**Nothing in this document ran on a GPU.** No kernel described here was executed. The build ran on the host CPU only (nix build, `ctest -L cpu`), and the GPU parity test was compiled and never run. Every performance figure is either quoted from `docs/profile.md` (with its source) or marked ESTIMATE with its arithmetic. The only numbers about the new kernel that are not estimates are the register counts from the build (section 7).

Patch: `patches-fuse/0201-inkling2-BASALT_INK_FUSE-decode-combine-v2-bit-ident.patch`, applied after `patches/0001..0006` on the pin `6035661e`. Flake attrs: `basalt-fuse`, `basalt-fuse-tests` (`nix/fuse.nix`). GPU plan: `decode-fusion-run-plan.md`.

## 1. Scope and baseline (quoted, not re-derived)

Goal: cut the cost of the per-visit glue kernels of an Inkling 2 Mini decode window, with bit-identical output, selectable by `BASALT_INK_FUSE=0/1` (default 0).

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
