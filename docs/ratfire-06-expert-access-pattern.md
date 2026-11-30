# RATFIRE 06: expert kernels, the access pattern was the bottleneck (patch 0037, adopted)

Date: 2026-11-30 00:20-01:30 PST. GPU time: parity runs about 1 min, 8 A/B profiled cells (about 2.5 min each), one end-to-end 4-cell run, microbenchmarks about 1 min. Service down during each A/B (about 25 min in total).

## Byte accounting
- The grid is an upper bound fixed on the host: `max_tiles(pairs, n_expert, TT) = ceil(pairs/TT) + min(pairs, groups)` tiles x 36 row blocks (`experts.cu gate_up_one`). At 4 streams that is 108 tiles for 96 pairs; blocks past the real tiles exit after `find_tile`. The ncu DRAM traffic (about 116 MB a gate_up call) matches about 39 real experts x 2.99 MB, not 108.
- 0035 (rejected): a grid-stride loop with a grid of resident CTAs (`BASALT_XT_PERSIST`). Controlled A/B: gate_up 98 vs 100 us, aggregate 520 vs 517 tok/s. The empty blocks were already free.

## Access-pattern microbenchmark (`tools/ratfire-xt-pattern/bench.cu`, 119 MB of gate_up-shaped weights, 1,440 CTAs)
| pattern | GB/s |
|---|---|
| contiguous, 16 B or 8 B loads | 1,599 |
| the kernel's order: 64 rows x 72 B pieces at the 1,296 B row stride, 18 chunks | 1,044 |
| same, after one `cp.async.bulk.prefetch.L2` of each contiguous half | 1,354 |
| strip with 144 / 216 / 432 B pieces | 1,373 / 1,473 / 1,558 |

Load width does not matter; the run length a row per stage does. The kernel's 67% of DRAM peak at 4 streams is this pattern.

## Patches
- 0036 `BASALT_XT_L2PF=1`: one bulk L2 prefetch per item of its contiguous weight runs (gate rows, up rows; down rows before its PDL wait). Alone: expert time -4%, aggregate within noise. With wide stages it costs time. Kept off.
- 0037 `BASALT_XT_U=3`: NVFP4 8- and 16-entry tiles (`SmallU`, `MidU`) whose pipeline stages carry three 128-value chunks, 216 contiguous bytes a row (2 stages; MidU 80 KB of shared memory, 1 CTA an SM). The products still run chunk by chunk, then by half, in K order, so every entry's bits are unchanged. MXFP8 and Wide tiles unchanged. Build `basalt-ratfire-xu` (`/nix/store/bff9dw6a0m0nmpvbk4yib48f5rlzkl3g-basalt-inkling2-ratfire-xu-0.5.7`) = ratfire + 0036 + 0037.

## Verification
- `inkling2_experts_parity` at U=0, U=3, and U=3 with L2PF=1: PASSED; every line identical to U=0, including the max-abs-vs-CPU figures (same bits) and the bitwise segment and off-card checks.
- Controlled A/B (fresh server per setting, warm-up cell, then a captured identical 4x16Ki struct cell, `tools/ratfire-xt-ab.sh`):

| setting | expert time per gate_up+down | NVFP4 gate_up 8 / 16 entries | NVFP4 down 8 / 16 | all kernels | agg tok/s | replies identical |
|---|---|---|---|---|---|---|
| U=0 (a0, b0) | 162.8 / 159.6 us | 95.8 / 135.3, 93.7 / 132.6 | 53.4 / 69.6, 52.4 / 67.7 | 4,855 / 4,905 ms | 527 / 513 | 16/16 |
| U=3 (a3, b3) | 130.9 / 130.9 us | 69.9 / 94.4, 70.2 / 91.9 | 47.9 / 50.2, 48.8 / 48.2 | 4,493 / 4,390 ms | 553 / 565 | 16/16 |
| U=3 + L2PF | 145.3 us | 79.8 / 105.0 | 51.9 / 56.6 | 4,601 ms | 540 | 16/16 |

Expert time -19%, gate_up -26 to -30%, all decode kernels -8 to -10%.
- End to end on the production unit (fixed `--run-id rfspec`, greedy) against the production-build run `ratfire-spec-8`: 1x coding 302 to 316 (+5%), 1x struct 323 to 328 (+2%), 4x coding 478 to 501 (+5%), 4x struct 587 to 628 (+7%). Replies identical on 28 of 30. The two others are the 4x struct agent 2 near-tie (`"FILE"`/`"file"` on turn 1, `.py`/`py` on turn 3), which flips the same way under `--spec 4` with the unchanged kernels: batch composition, not this patch (doc 03).

## Production
Adopted 01:2x PST through the runtime drop-in: `basalt-ratfire-xu` with `BASALT_XT_U=3` plus the checkpoint settings (stride 2048, msg 2, slot-all). A reboot returns to the frozen configuration. Rollback: `ratfire-set.sh` with the ratfire binary and no `EXTRA_ENV`, or delete the drop-in.

## U=6 (patch 0038, rejected)
`BASALT_XT_U=6`: the 8-entry NVFP4 gate/up tile at six chunks a stage (432 B a row, 80 KB of shared memory, one CTA an SM); the rest stays at U=3. Parity identical to U=0. Controlled A/B, two runs each: gate_up 8-entry 72.2 / 70.1 us at U=3 vs 74.7 / 76.9 us at U=6; aggregate 556 / 556 vs 561 / 557 tok/s; replies 16/16 identical. Occupancy loss cancels the longer runs. U=3 stays.
Incident: the A/B script's `restore` pointed at the pre-0037 build, so production ran without U=3 for a few minutes after the A/B; fixed (restore now sets `basalt-ratfire-xu` with `BASALT_XT_U=3`).

## Next in this line
- MXFP8 tiles (the 6 MXFP8 layers): 132 B chunks, a different staging path; same idea, not attempted.
- Wide tiles (32 entries, prefill-like batches): not measured.
