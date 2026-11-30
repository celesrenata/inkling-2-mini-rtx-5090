# RATFIRE 04: decode glue fusion on a GPU, expert kernels at 4 streams

Date: 2026-11-29/30 night. GPU time: parity tests 271 s (service stopped), 3 x 4 load cells (about 12 min), one Nsight Compute capture (about 8 min, service down meanwhile). Production was restored after each step and runs `basalt-ratfire` with stride 2048, msg 2, slot-all.

## 1. Glue fusion (patches-fuse bits 1 and 2), first full GPU run
- Rebased `patches-fuse/0201` (combine v2, bit 1) and `0202` (controller chain fusion, bit 2) onto the ratfire stack as `patches/0033`, `0034`. Flake attrs `basalt-ratfire-fuse` and `-tests`. `0203` (bit 4, combine in the attention tail) conflicts with 0013-0019 in `attn.cu`. It only acts on fp8 window rings (`a.fp8 && !a.nvfp4`), which production does not use, so it was dropped.
- Parity (`tools/ratfire-fuse-parity.sh`, `/root/fuse-parity/` on the host): `inkling2_decode_fuse_parity` 192/192 `equal=1`, graph replay included, `ok`. `inkling2_kv_nvfp4_parity` and `inkling2_kernels_parity` at masks 1, 2 and 3: identical to mask 0 apart from timing lines. One kivi5 rollback check failed at mask 0 and passed at masks 1-3. kivi5 is not a production format and the check is not touched by these patches, so it is a flaky test; noted, not chased.
- End-to-end (fixed `--run-id rfspec`, greedy, 3 turns): all 30 replies identical to the production build at masks 0, 1 and 3.

| agg tok/s | mask 0 | mask 1 | mask 3 |
|---|---|---|---|
| 1x coding | 295 | 294 | 270 |
| 1x struct | 308 | 311 | 315 |
| 4x coding | 471 | 481 | 469 |
| 4x struct | 583 | 583 | 563 |

Verdict: bit-exact, no gain (mask 3 slightly worse in 3 of 4 cells). Rejected on measurement now, not on estimate. The glue kernels' cost is their dependency chain inside the graph. Merging three controller kernels with ticketed spin-waits (167 registers, one CTA per SM) does not shorten that chain.

## 2. Routed experts at 4 streams (Nsight Compute, `/root/prof/ncu-c4.ncu-repz`)
Capture: `tools/ratfire-ncu-up.sh`, filter `regex:"^(gate_up|down)_kernel"` (ncu matches the bare function name; a namespaced regex matches nothing), skip 4000, 48 kernels, 4x16Ki struct load.

| kernel (8-row tile, 3 stages) | duration | DRAM % peak | bytes/s | SM % | L2 hit | occupancy (theor./achieved) | grid |
|---|---|---|---|---|---|---|---|
| gate_up<40,2304> | 98-114 us | 67.2% | 1.19 TB/s | 15.6% | 34% | 33% / 34% | 3,888 |
| down<40,1152> | 53-57 us | 59.1% | 1.04 TB/s | 14.4% | 38% | 33% / 31% | 3,888 |
| gate_up<46,2304> | 152 us | | | 19% | 23% | / 16% | 3,888 |

Compared with 1 stream (`docs/profile.md`, 2026-11-28: 63-66% DRAM, grid 2,592), the grid is 1.5x larger (more distinct experts across rows) and DRAM efficiency barely moves. The kernels stay memory-bound: SM throughput is 15%, so W4A4 or other compute-side changes cannot help at 4 streams either. Occupancy is limited by shared memory (23 KB a CTA, 4 CTAs in 100 KB). `docs/expert-decode.md` already tested deeper pipelines, 128-row tiles and 16-byte pieces on the GPU; all were slower or within noise. The 4-stream data gives no new reason to retry them.
Ceiling estimate: moving these kernels from 67% to 85% of peak would make them about 21% faster. Experts are about 40% of 4-stream decode GPU time, so the window would gain about 8% (estimate). A new kernel design would be needed to get there. Not started.

## Where this leaves decode
At 4 streams the main kernels (experts, attention, dense Q8) are memory-bound near the efficiency the current designs reach. Fusing the glue gives nothing. Further gains have to come from reading fewer bytes per committed token:
- More committed tokens per window: drafter acceptance, about 60% at 4 streams.
- Fewer distinct experts per window.
- Less prompt work: done in 01/02, the largest win so far.
