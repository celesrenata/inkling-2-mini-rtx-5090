# NVFP4 reader generation D: resource report (d1, d2, d3, x1)
**Nothing in this document ran on a GPU.** Every number is either read from `ptxas`/`cuobjdump` of binaries that were built on the host and never executed (labelled "measured at build time"), computed from those numbers by arithmetic, or an estimate marked (est.). No timing, instruction count at run time, occupancy or error figure for d1..x1 exists. Raw records: `results/2026-11-27-nvfp4-reader-d-static/{d1,d2,d3,x1}.txt`. Patches 0006 to 0009; plan: `.agents/tasks/nvfp4-reader-d/plan.md`.

## Registers, spills, shared memory, blocks per SM
Source: `cuobjdump --dump-resource-usage | c++filt` of the `inkling2_kv_nvfp4_parity` binary of each `-tests` build. `SHARED` is the cuobjdump figure, which already includes the 1,024 B per-block reserve; "dynamic" is the dynamic shared memory the launcher requests. Spills are 0 and STACK is 0 for every row (ptxas `-v`: 0 bytes spill stores/loads). Usable shared memory per SM is 102,400 B and 65,536 registers (sm_120, as used by `tools/nvfp4-reader-d/budget.py`); blocks per SM = min(by registers at 128 threads, by shared memory, hardware cap). Blocks per SM is arithmetic on these limits, not an `ncu` occupancy reading.

| Kernel | Mode | Regs | Spill | SHARED (incl. 1,024 B) | Dynamic | Smem per block | Blocks/SM by smem | by regs | Blocks/SM |
|---|---|---|---|---|---|---|---|---|---|
| `attn_mma_kernel<false,16,64,true,2>` | b2 BM16 | 132 | 0 | 24,128 | 18,432 | 42,560 | 2 | 3 | 2 |
| `attn_mma_kernel<false,32,64,true,2>` | b2 BM32 | 180 | 0 | 29,824 | 18,432 | 48,256 | 2 | 2 | 2 |
| `attn_mma_kernel<false,16,32,true,4>` | c BM16 | 96 | 0 | 14,400 | 13,824 | 28,224 | 3 | 5 | 3 |
| `attn_mma_kernel<false,32,32,true,4>` | c BM32 | 168 | 0 | 19,072 | 13,824 | 32,896 | 3 | 3 | 3 |
| `attn_nvfp4_d_kernel<16,1>` | d1 BM16 | 173 | 0 | 22,848 | 20,480 | 43,328 | 2 | 2 | 2 |
| `attn_nvfp4_d_kernel<32,1>` | d1 BM32 | 198 | 0 | 27,264 | 20,480 | 47,744 | 2 | 2 | 2 |
| `attn_nvfp4_d_kernel<16,2>` | d2 BM16 | 173 | 0 | 22,848 | 20,480 | 43,328 | 2 | 2 | 2 |
| `attn_nvfp4_d_kernel<32,2>` | d2 BM32 | 198 | 0 | 27,264 | 20,480 | 47,744 | 2 | 2 | 2 |
| `attn_nvfp4_d_kernel<16,3>` | d3 BM16 | 127 | 0 | 1,024 | 19,776 | 20,800 | 4 | 4 | **4** |
| `attn_nvfp4_d_kernel<24,3>` | d3 BM24 | 168 (cap) | 0 | 1,024 | 21,984 | 23,008 | 4 | 3 | **3** |
| `attn_nvfp4_d_kernel<32,3>` | d3 BM32 | 168 (cap) | 0 | 1,024 | 24,192 | 25,216 | 4 | 3 | **3** |
| `attn_nvfp4_d_kernel<16,4>` | x1 BM16 | 127 | 0 | 1,024 | 19,776 | 20,800 | 4 | 4 | 4 |
| `attn_nvfp4_d_kernel<24,4>` | x1 BM24 | 127 | 0 | 1,024 | 21,984 | 23,008 | 4 | 4 | 4 |
| `attn_nvfp4_d_kernel<32,4>` | x1 BM32 | 128 | 0 | 1,024 | 24,192 | 25,216 | 4 | 4 | 4 |

Notes:
- b2 (also `c` and `legacy`) rows are repeated from `results/2026-11-27-ncu/` and the earlier build records. The `c` regs/smem come from the numbers recorded in `docs/nvfp4-reader-test-plan.md`; `c` BM16 by registers is 5 but the shared-memory limit gives 3.
- d1/d2 static plus dynamic is 46,720 B (BM32) and 42,304 B (BM16) without the reserve, both under 48,000 B. d1 and d2 have identical resources (d2 only changes the decode instructions).
- d3 uses `__maxnreg__` (128 for BM16, 168 for BM24/BM32 at VER 3), not `__launch_bounds__(128,4)`; nvcc 13.3 rejects both together. x1 uses `__maxnreg__(128)` for every class.
- Per-block residency of d3 with 4 blocks per SM needs at most 24,576 B (= 102,400 / 4 - 1,024). BM32 (24,192) and BM24 (21,984) fit by shared memory but not by registers.

## Resource gate (plan item 14) for d3
Rule: at most 128 registers, 0 spills, at most 24,576 B. BM16 passed. BM24 and BM32 failed the 128-register gate: at the cap they spill (BM24 136 B, BM32 212 B with the PV loop unrolled; 64 B and 176 B with it not unrolled), even after two-pass `exp2f` (P stored per pass). They take the documented fallback `__maxnreg__(168)`, 0 spills, 3 blocks per SM. The 168-register cap also needs `#pragma unroll 1` on the PV k-step loop (BM24 at 168 unrolled still spills 40 B). Cause: Q fragments (BM32 64 regs, BM24 48) plus the accumulator (32) and loop state stay live through softmax and PV. Not tried: re-reading Q fragments from shared memory, splitting the K tile over two m-passes. Consequence: with 3 blocks per SM, 3 x 170 = 510 slots for 512 blocks, so a small tail remains for BM24/BM32. The profiled workload (8 rows x group 3 = M 24) is BM24, so d3 does not remove the 1.5-wave tail on it. Only M <= 16 launches get 4 blocks. x1 reaches 4 blocks in all three classes because dropping the K decode frees registers.

## Budget arithmetic (`tools/nvfp4-reader-d/budget.py`, exit 0, PASS)
Planned d3 layout in bytes (K raw slot 5,120 + V raw slot 5,120 + score tile + V panels 5,120 + row state; the Q staging area aliases the start of the blob):

| Class | Blob | K slot | V slot | Score tile | Panels | State | Q stage (aliased) | Blocks/SM planned |
|---|---|---|---|---|---|---|---|---|
| BM32 | 24,192 | 5,120 | 5,120 | 8,192 | 5,120 | 640 | 8,704 | 4 |
| BM24 | 21,984 | 5,120 | 5,120 | 6,144 | 5,120 | 480 | 6,528 | 4 |
| BM16 | 19,776 | 5,120 | 5,120 | 4,096 | 5,120 | 320 | 4,352 | 4 |

Limit 24,576 B = 102,400 / 4 - 1,024; 4 blocks x 170 SMs = 680 slots >= 512 blocks. The script's "measured" section (from the cuobjdump numbers above) prints BM32 and BM24 at 168 regs as 3 blocks per SM (by smem 4, by regs 3) and BM16 at 127 regs as 4.

## SASS mix (static counts, `cuobjdump -sass`, not executed)
b2 reference: measured dynamic 1,784 warp instructions per 64-key chunk (`results/2026-11-27-ncu/ncu6-b2.txt`, executed 233,843,136 for the profiled launch). The d numbers below are **static** instruction counts of the chunk loop per warp-chunk, the relative-bias path compiled out (this is the path almost every chunk of a 262,144-key row runs; the bias path executes in the last 17 chunks of a row and adds about 740 instructions, 256 LDG + 256 FFMA). Static and dynamic counts are not the same quantity, so the comparison to b2 is an estimate.

| Kernel | Instr per warp-chunk (static, no rel) | Change vs b2 1,784 (est.) |
|---|---|---|
| d1 BM16 / BM32 | 1,037 / 1,091 | about -42% / -39% (est.) |
| d2 BM16 / BM32 | 904 / 956 | about -49% / -46% (est.) |
| d3 BM16 / BM24 / BM32 | 995 / 1,132 / 1,079 | about -44% / -37% / -40% (est.) |
| x1 | not extracted | est. only (plan: about 600) |

With the bias path the full chunk loop is d1 BM32 1,831 and d2 BM32 1,699 static instructions. d3 chunk-loop counts with bias: 1,597 / 1,672 / 1,705 for BM16 / BM24 / BM32. Highlights:
- d2 BM32: F2FP 76 and PRMT 16 (hardware `cvt` decode in use); d1 keeps the `prmt` decode.
- d3 BM16: HMMA 20 (QK 16 + PV 4) and 40 E2M1 unpack instructions; BM24: HMMA 40, 40 unpacks. LDSM falls to 3 to 4 per chunk loop (K comes straight from the raw ring).
- d3 executes **more** instructions per chunk than d2 (plan est. about 800 was not met), so any d3 gain has to come from residency (BM16) and fewer barriers (3 against 4 per chunk).
- x1: OMMA.SF.16864 x4 (BM16) or x8 (BM24, BM32) for QK, replacing 16 or 32 HMMA.16816; the K decode is gone (8 E2M1 unpacks remain, V only); Q quantisation adds 8 `F2FP.SATFINITE.E2M1` and 1 E4M3 convert in the prologue.

## Estimates from the plan (est.; none measured)
Method: `time = instructions / IPC / (active/elapsed)` on the b2 profile. Wide error bars.

| Mode | Instructions | Time for the profiled launch (est.) |
|---|---|---|
| b2 (profile) | 233,843,136 executed, 1.51 waves, 16.7% occupancy, 32.5% DRAM (measured) | see `results/2026-11-27-ncu/` |
| d1 | -33% (plan) | about 470 to 540 us in the plan's frame (est.) |
| d2 | a further 5 to 10% off | about 440 to 510 us (est.) |
| d3 | -55% planned; static counts above do not support that | about 280 to 380 us (est.), which assumed the tail was gone; it is not for BM24 |
| x1 | QK 64 `m16n8k16` to 8 `m16n8k64` per warp-chunk | about 240 to 320 us (est.), plus Q-quantisation error |

The DRAM floor at 80% of 1.79 TB/s for 379 MB is about 265 us (est.). The plan expected d3 to win among the bit-identical modes; with the BM24 3-block fallback and its higher static instruction count that expectation is weaker, and the fallback expectation is d2. All of this is decided by the GPU window.

## Proofs that ran on the CPU (mac and host), none on a GPU
- `softmax_tree_check`: rows=1,000,000 mismatches=0 (the quad softmax xor tree equals the b2 sum order).
- `bank_model.py`, exit 0: d1 decode `STS.128` 4/4 wavefronts, ring `LDS.128` 4/4, score `LDS.128` 4/4, ldmatrix K/V/P at ideal; the b2 baseline in the same model: decode 8/4, score stores 4/1 (matches the 43% bank conflicts of the b2 profile).
- `ctest -L cpu`: 100% of 93 (1 skipped, `inkling2_tokenizer_test`) for the `-tests` build of every attr D1, D2, D3 and X1.
- Patches 0001..0009 apply in order on the pin `6035661e`.

## Open until a GPU window
Hash identity with b2 in all eight modes (`d1 d2 d3` are argued by the numerics contract, not shown); `mismatches=0` of the d decode selftest (open risk: cvt on `-0` and NaN scale words) and of the d fragment selftest; the x1 fragment layout (a wrong layout would show as a large `max_rel`); whether `invariant` and `batch` hold for x1; every timing, occupancy and instruction figure marked (est.). Recipes: `docs/nvfp4-reader-test-plan.md`.
