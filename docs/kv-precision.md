# KV precision: fp8 vs NVFP4

Evidence: `results/2026-11-27-kv-fp8-vs-nvfp4/`. Hardware: RTX 5090, 575 W limit, driver 620.70.06. Pack `Inkling-2-Mini-NVFP4-MX8.basalt`. The NVFP4 runs use the PR #702 patch series on the pinned Basalt (flake attr `basalt-nvfp4kv`, hand-merged, 13 hunks in 6 files). fp8 was run on both the pinned and the patched build.

## Quality: wikitext KLD, 100 chunks of 512, T=1
Base: `inkling2-bf16-base.kld` (sha256 `918fc09a...`, matches the published SHA256SUMS). That base is the official release's experts dequantized to BF16, not a true BF16 model.

| Build | KV | PPL | KLD mean | KLD p99 | KLD max | top-1 same |
|---|---|---:|---:|---:|---:|---:|
| pinned | fp8 | 7.0701 | 0.00431 | 0.0421 | 0.4993 | 97.05% |
| patched | fp8 | 7.0701 | 0.00431 | 0.0421 | 0.4993 | 97.05% |
| patched | nvfp4 | 7.0803 | 0.00665 | 0.0606 | 1.0847 | 96.43% |

Patched fp8 matches pinned fp8 exactly, so the patch does not change the fp8 path. NVFP4 raises mean KLD by 54% and doubles the worst-row KLD. Context here is 512 tokens, so this measures per-token KV rounding error only. It says nothing about long-context retrieval or coding. Basalt's own int8 KV KLD reference is 0.00402 to 0.00413 (PR #626 text), not measured by us.

## Decode cost per verify window at depth
One-shot CLI (`basalt --tokens-file`), random-token prompt, default speculation, 128 new tokens, single run each. The text is degenerate, so acceptance (and tokens per window) is not meaningful. Compare only "verify ms per window" between rows of the same depth.

| Depth | fp8 verify ms | nvfp4 verify ms |
|---:|---:|---:|
| 32,768 | 9.50 | 9.56 |
| 131,072 | 9.59 | 9.54 |
| 262,144 | 13.87 | 14.39 |
| 524,288 | fp8 did not fit (below) | 19.08 |

The NVFP4 reader in PR #702 shows no decode speed gain at 262K (3.7% slower, within unmeasured noise). No variance estimate yet. Reading the 4-bit cache should save bandwidth, so the expected win is not showing; it is not explained yet.

## Capacity
With `--max-context 526336` the engine sized the KV pool at 10,248 MiB in both runs. fp8 reported 524,288 positions and refused the 524,416-token request ("3 MiB free, 40 MiB needed"). NVFP4 reported 526,336 positions and ran the request; the 114 s prompt time includes 524K prefill. This shows NVFP4 fits at least about 0.4% more positions than fp8 in this pool. It does not show maximum capacity for either format, because the pool size appears to follow the requested context. Next: run both with `--max-context 1048576` and read the reported positions.

## Capacity at `--max-context 1048576` (second window)
Same card plan in both runs: 27.84 GiB free, experts 14.62 GiB resident, KV pool 10,248 MiB (`cap1m-*.txt`).

| KV | Positions in the pool |
|---|---:|
| fp8 | 524,288 |
| nvfp4 (PR #702) | 747,110 |

NVFP4 gives 1.425x the positions in the same pool. Neither reaches 1,048,576 with all experts resident. Reaching 1M needs either elastic expert spill, or a larger pool at the cost of resident experts. Neither was tested. The 747,110 figure is the pool size the engine reports. No request was run at that depth.

`--kv k8v4` and `--kv q4_0` are rejected for Inkling 2 ("the attention caches are fp16, fp8, int8 or nvfp4"), so a K8:V4 split is not available without new code. That code now exists as patches 0013 to 0015 (E4M3 K, NVFP4 V, 208 B per head, accepted as `--kv k8v4`; compiled and CPU-tested only, not run on a GPU): `kv-k8v4.md`, GPU steps in `kv-k8v4-run-plan.md`.

## Not done
Long-context retrieval and coding quality for NVFP4, drafter KV format, PCIe under load, concurrency, a variance estimate on any timing. Accuracy work on the NVFP4 writer (scale search, key rotation, near tail): `nvfp4-accuracy.md`, GPU steps in `nvfp4-accuracy-run-plan.md` (not run on a GPU).

## Kernel-alone read time, 8 verify rows, one full-attention layer (`inkling2_kv_nvfp4_parity --bench`, 3 runs, `bench-kernel-*.txt`)
Time per call at depth 262,144, in microseconds, runs 1/2/3. GB/s is the bench's own figure (bytes of one row's K and V per time).

| Format | us (3 runs) | GB/s | Note |
|---|---|---:|---|
| fp16 | 951 / 978 / 931 | about 1130 | |
| fp8 | 654 / 670 / 675 | about 800 | |
| int8 | 530 / 530 / 556 | about 1100 | different reader (`mma_decode`) |
| nvfp4 | 691 / 689 / 731 | about 470 | 0.34 GB per layer at 262K |

Times at 131,072 are about half. Times scale linearly with depth, so there is no 32K to 131K flatness in the kernel itself. Eight layers at 262K give about 5.4 ms (fp8) and 5.6 ms (nvfp4), which matches the in-engine increase of 4.4 and 4.8 ms. The in-engine cost is kernel time, not hidden overlap. The int8 reader reads more bytes than nvfp4 and finishes in 77% of the time, so the NVFP4 reader is the slow part, not the format. An NVFP4 reader that reached int8's 1100 GB/s would take about 300 us per layer, 2.3x faster than now.

## NVFP4 reader patches A, B, C on the GPU (`results/2026-11-27-nvfp4-reader/`)
Build: `basalt-nvfp4kv-readerC-tests` (all modes in one binary, selected by `BASALT_NVFP4_READER`), baseline `basalt-nvfp4kv-tests`. Same machine state as the earlier runs (SM clock 2842 MHz, 342 W, 56 C after).

Correctness: parity exit 0 in all five modes. The decode self-test reports 68,157,440 words, 0 mismatches. The `hash=` of every case is identical in `a`, `b2`, `b3` and `c` compared with `legacy`, so the output bits are the same. `finite`, `invariant`, `launch_bound` all 1.

Kernel-alone time, one full-attention layer, 8 rows, nvfp4, microseconds (3 runs each):

| Mode | 131,072 | 262,144 |
|---|---|---|
| legacy (PR #702) | 368 / 369 / 346 | 715 / 710 / 714 |
| a (prmt decode) | 358 / 336 / 378 | 694 / 686 / 708 |
| b2 (cp.async, 2 stages) | 293 / 291 / 323 | 590 / 590 / 592 |
| b3 (3 stages) | 516 / 514 / 512 | 990 / 1000 / 1008 |
| c (KH=32 variant on the half_kv launch) | 331 / 333 / 331 | 599 / 622 / 592 |
| fp8 reference | | 665 / 664 / 689 |

Reading: patch B with 2 stages is 17% faster than the PR #702 reader and about 11% faster than fp8 at 262K. The decode change alone (A) is within noise. Three stages is much slower (one block per SM). C does not beat B2 here. The goal of about 300 us per layer (int8-class efficiency) is not reached: b2 is at 590 us, about 570 GB/s. The remaining cost is not explained; the host has no `ncu` or `nsys`. The bench's deepest NVFP4 depth is 262,144, so nothing here covers 524K.

## Nsight Compute profile of the NVFP4 reader at depth 262,144 (`results/2026-11-27-ncu/`)
Tool: nsight_compute 2026.3.1.2 from nixpkgs (store path `06y381q4...`). Profile of `inkling2_kv_nvfp4_parity --bench`, kernel launch ordinal 2029+ (the 262,144-depth, 8-row launch), `--set full`. ncu locks clocks, so durations are higher than in the unprofiled bench (795 us legacy, 662 us b2 vs 713 and 590).

| | legacy `<0,32,64,1,0>` | b2 `<0,32,64,1,2>` |
|---|---:|---:|
| Duration under ncu | 795 us | 662 us |
| DRAM throughput | 26.9% | 32.5% (574 GB/s) |
| Registers per thread | 143 | 180 |
| Dynamic shared per block | 0 | 18.4 KB |
| Block limit by registers | 3 | 2 |
| Theoretical / achieved occupancy | 16.7% / 16.0% | 16.7% / 16.6% |
| Issued warp per scheduler | 0.29 | 0.29 |
| Executed IPC (active) | 1.14 | 1.14 |
| Warp cycles per issued instruction | 6.7 | 6.9 |
| L2 hit rate | 19% | 39% |

The reader is not bandwidth-bound and not latency-bound on one stall alone. For b2, about 31% of stall cycles are fixed-latency ALU dependencies and about 30% are MIO scoreboard waits (shared-memory / `ldmatrix` traffic); the rest is spread. The grid is 512 blocks of 128 threads and only 2 blocks fit per SM, so 8 warps per SM are active: too few to hide latency, and DRAM stays at one third of peak. Patch B lowered time by raising L2 hits and hiding some load latency but raised registers from 143 to 180, which keeps residency at 2 blocks per SM. The path to int8-class throughput is lower register use and more resident warps (or more independent work per warp), plus fewer ALU instructions per byte, not deeper staging.

## NVFP4 reader D (d1, d2, d3) and X1 on the GPU (`results/2026-11-27-nvfp4-reader-d/`, `results/2026-11-27-d1-e2e/`)
Build `basalt-nvfp4kv-readerX1-tests` (all modes, `BASALT_NVFP4_READER`). Parity and extended parity exit 0 in every mode. `hash=` of d1, d2, d3 equals legacy in every case, so they are bit-identical. x1 (experimental, NVFP4 Q, QK on `mma.kind::mxf4nvf4`) changes numerics as designed: kernel max_rel about 0.05 vs the CPU reference, against about 7e-4 for the exact modes.

Kernel-alone, one full-attention layer, 8 rows, depth 262,144, microseconds, 3 runs (same window; SM 2835 MHz, 385 W, 68 C after):

| Mode | us | vs legacy | vs fp8 (654 / 688 / 674) |
|---|---|---:|---:|
| legacy (PR #702) | 692 / 693 / 714 | | |
| b2 | 606 / 573 / 572 | -16% | |
| c | 593 / 617 / 616 | -12% | |
| **d1** | **340 / 342 / 342** | **-51%** | **-49%** |
| d2 | 335 / 336 / 371 | -50% | |
| d3 | 339 / 357 / 335 | -50% | |
| x1 (experimental) | 234 / 251 / 234 | -66% | |

d1, d2 and d3 land within noise of each other, so d1 (the first, simplest change) is the candidate. d1 reaches the int8-class goal set earlier (about 300 to 350 us).

### d1 in the engine (`basalt-nvfp4kv-readerD1`, `--kv nvfp4`, same random-token prompts and method as the first sweep)
Verify ms per window, single runs; acceptance is meaningless on these prompts, compare verify only.

| Depth | legacy | d1 | fp8 (first sweep) |
|---:|---:|---:|---:|
| 32,768 | 9.58 | 9.23 | 9.50 |
| 131,072 | 9.57 | 8.22 | 9.59 |
| 262,144 | 14.58 | 11.60 | 13.87 |
| 524,288 | 18.87 | 13.32 | did not fit |

At 262K, d1 is 20% faster per window than legacy NVFP4 and 16% faster than fp8. At 524K it is 29% faster than legacy. Wikitext KLD (100 chunks) is identical to legacy to every printed digit (KLD mean 0.00665, top-1 96.43%), as expected from bit-identical outputs.
