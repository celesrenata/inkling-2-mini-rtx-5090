# RATFIRE II: Nsight Compute profile of the IQ expert kernels vs native (2026-11-30 ~04:00 PST)

Window: 189 s with production stopped (restored and verified). Driver `tools/ratfire2/ncu-window.sh`, job `ncu-job.sh`. Raw: `results/ratfire2/ncu-1/{G2,N}.csv` (ncu details page); the `.ncu-repz` files are on the host in `/root/prof2/`.

## Limits of this sample (read first)
`basalt-bench -t conv` ran the engine under ncu (`gate_up|down` kernels, skip 4000, count 200, sections SoL, memory, occupancy, launch, warp state, compute, instructions). The bench reported "the engine exited during the request" in both runs, after ncu had captured only **23 IQ kernels (G2) and 7 native kernels (N)**. I did not find out why the engine exited (its log is deleted by the bench). All captured kernels are the **Small (8-entry) variant** from early decode: IQ gate/up types 16 (IQ2_XXS), 17 (IQ2_XS), 18 (IQ3_XXS), 21 (IQ3_S), 22 (IQ2_S), IQ down type 20 (IQ4_NL). Not captured: IQ1_S, Q2_0, the 16-entry Mid variants, native MXFP8. Different layers and routed experts differ between the two runs, so per-kernel byte counts are not matched pairs; per-byte rates are the comparable quantities.

## Result (means over captured kernels; peak DRAM 1,792 GB/s)
| kernel | n | time us | MB read | GB/s | DRAM % of peak | warp inst per KB | issue slots busy | regs | theoretical / achieved occupancy % | cycles per issue |
|---|---|---|---|---|---|---|---|---|---|---|
| native gate_up NVFP4 | 4 | 35.7 | 44.9 | **1,257** | 70.0 | 150 | 11.5% | 126 | 16.7 / 15.7 | 12.9 |
| native down NVFP4 | 3 | 26.4 | 22.5 | 850 | 47.4 | 203 | 10.5% | 131 | 16.7 / 15.8 | 12.5 |
| IQ gate_up IQ2_XXS | 2 | 49.2 | 20.9 | 426 | 23.9 | 1,530 | 41.1% | 165 | 25.0 / 21.5 | 5.3 |
| IQ gate_up IQ2_XS | 2 | 59.4 | 32.3 | 545 | 30.3 | 1,201 | 41.3% | 158 | 25.0 / 21.4 | 5.5 |
| IQ gate_up IQ3_XXS | 4 | 70.0 | 39.8 | 568 | 31.6 | 957 | 35.0% | 167 | 16.7 / 15.8 | 4.4 |
| IQ gate_up IQ3_S | 3 | 60.4 | 38.4 | 635 | 35.4 | 894 | 35.6% | 194 | 16.7 / 15.0 | 4.5 |
| IQ gate_up IQ2_S | 1 | 84.1 | 39.5 | 470 | 26.2 | 1,140 | 33.8% | 162 | 16.7 / 15.4 | 4.7 |
| IQ down IQ4_NL | 11 | 42.8 | 28.0 | 655 | 36.3 | 646 | 26.1% | 103 | 33.3 / 26.8 | 9.6 |

## What it says
1. **Native expert kernels are memory-bound and efficient; IQ kernels are neither.** Native gate/up runs at 70% of peak DRAM with 11% issue-slot utilization. IQ gate/up reaches only 24-35% of DRAM peak, so the IQ kernels deliver 0.34-0.50x native's bytes per second.
2. **The IQ kernels execute 6-10x more warp instructions per byte** (900-1,530 vs 150 for gate/up; 646 vs 203 for down). Decode of the codebook formats (grid lookups, sign and bit extraction, scale application) dominates. The lower the bit width, the worse: IQ2_XXS is 1,530 instructions per KB.
3. **They are not simply issue-bound either.** Issue slots are 26-41% busy, and the SM throughput is 34-44%. With theoretical occupancy of only 16.7-25% at 158-194 registers and cycles-per-issue of 4.4-5.5, the warps run long dependent chains (table lookup then combine then MMA) with too few warps to hide the latency. The limiter is a mix of instruction bloat and low occupancy; nothing is saturated.
4. **Down (IQ4_NL) is better but still 0.77x native's bandwidth** (655 vs 850 GB/s) at 3.2x the instructions per byte, and **IQ4_NL down reads more bytes per expert than native NVFP4 down** (28.0 vs 22.5 MB in these samples; the layer-level sizes agree: ISTA keeps IQ4_NL down in 21 of 24 layers). The ISTA byte savings are almost entirely in gate/up.

## Upside if the IQ kernels reached native-like DRAM efficiency (1,257 GB/s), by arithmetic on the captured byte counts
Gate/up: IQ3_XXS 31.7 us vs native 35.7 (-11%), IQ3_S 30.5 (-15%), IQ2_XS 25.7 (-28%), IQ2_XXS 16.6 (-53%); down IQ4_NL at native-down efficiency 33 us vs native 26.4 (+25% slower, more bytes). Visit-weighted over the ISTA mix the expert time would end up roughly 20-30% below native, and expert time is only part of a decode step. That is a ceiling, not an estimate of a result, and it buys it with the all-IQ pack's KLD of 0.041.
Today's measured end-to-end cost is the opposite sign (all-IQ decode -9%, prefill -36%), so closing the kernel gap would recover the lost speed first.

## Consequence for the plan
- For **speed**, the IQ route has a small ceiling (about 20-30% of expert time, a smaller share of the step) at a large quality cost. It is not worth a kernel campaign by itself.
- For **capacity** (the 3.5-4.3 GiB profiles), the kernel gap is the price of the hybrids: H3 loses 6-21% throughput. Fixing the kernels makes the capacity route cost KLD only. The levers the profile points to, in order: (a) offline repack so each 16-byte load decodes with a few `prmt`/LUT instructions instead of generic grid logic, aiming at an instruction count near 300 per KB; (b) more warps in flight (cut registers below 128 for gate/up, or two CTAs per SM) to cover the lookup latency; (c) contiguous-run staging as in RATFIRE 0037 for the compressed rows, since the DRAM rate is far from saturated and the access pattern has not been examined yet. None is started.
- Ask first: is the 4x256Ki capacity target worth the KLD hit at all? A-mse plus FP8 drafter KV is the cheaper capacity path and does not depend on these kernels.
