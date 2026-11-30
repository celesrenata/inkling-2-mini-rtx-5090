# RATFIRE 03: decode profile at 1 and 4 streams, draft-depth sweep

Date: 2026-11-29 22:50-23:20 PST. Build `basalt-ratfire` (`/nix/store/qfx3fm39...-basalt-inkling2-ratfire-0.5.7`), production settings plus stride 2048, msg 2, slot-all. GPU time: about 6 minutes of profiled load and 6 load cells of about 1 minute each. The service was down for about 4 minutes while the profiled server ran (my `pkill` pattern also killed its own ssh session; harmless, but it cost a restart).

## Method
`tools/ratfire-prof-up.sh` stops the unit and runs the same server by hand with the engine under `nsys launch --cuda-graph-trace=node`. The engine wrapper must carry the binary's flag strings, because `serve/config.py engine_flags_of` scans the engine binary's bytes. Captures: `nsys start/stop --session=rf` around one `inkling2-load` cell each (16Ki coding, 3 turns, `--run-id rfprof`). `tools/ratfire-prof-down.sh` restores the unit. Timeline facts: `tools/ratfire-prof-timeline.py` on the sqlite export. Reports on the host: `/root/prof/c{1,4}.nsys-rep`.

## Timeline
| | span | kernels | summed kernel time | busy union | overlap | busy share |
|---|---|---|---|---|---|---|
| 1 stream | 4.87 s | 395,920 | 6.64 s | 4.41 s | x1.51 | 90% |
| 4 streams | 11.11 s | 506,529 | 13.32 s | 10.44 s | x1.28 | 94% |

Gaps under 20 us total 0.02-0.03 s. Launch gaps are not a cost: the graphs keep the GPU fed. The several "streams" in the trace are parallel branches inside the captured graphs, not per-slot passes. Batch windows already run all slots in one pass through the weights (`docs/design/batching.md`, `batch_stage`).

## Kernel time by class (summed, per window, about 446 / 462 router passes / 48)
| class | 1 stream ms/window | 4 streams ms/window |
|---|---|---|
| small per-visit glue (mix_norm, prepare, attn_combine, post_attn, ctrl_*, router, read-ahead, prefetch) | 5.59 | 8.74 |
| routed experts gate_up | 2.80 | 7.39 |
| routed experts down | 2.29 | 3.88 |
| dense Q8 projections | 1.77 | 2.32 |
| attention reads | 0.87 | 1.59 |
| prefill (interleaved) | 1.56 | 4.91 |

Summed times overlap (x1.3-1.5), so the column is a share, not wall time. At 4 streams the 8-row expert tile averages 111 us (52 us at 1 stream) and a 16-row tile config appears (154 us). Expert cost grows 2.6x for 3.8x the committed tokens per window.

## Draft acceptance (server done lines)
1 stream: 361-406 tok/s, acceptance 57-65%, 2.7-3.4 tokens per window. 4 streams: 103-236 tok/s per stream, acceptance 41-93% (mostly 55-62%), 2.6-3.9 tokens per window.

## Draft-depth sweep (hypothesis rejected)
The hypothesis: at 4 streams the extra verify rows cost more than their accepted tokens. That would hold if `DraftPolicy` mis-sizes batch windows, which it sizes from solo-window cost shapes (`observe_batch` takes no time). Test: `--spec 8` (default), `4`, `3`, fixed `--run-id rfspec`, greedy, 3 turns.

| agg tok/s | spec 8 | spec 4 | spec 3 |
|---|---|---|---|
| 1x coding | 302 | 289 | 271 |
| 1x struct | 323 | 314 | 296 |
| 4x coding | 478 | 466 | 439 |
| 4x struct | 587 | 594 | 553 |

The default is best or within noise everywhere, so a shallower static depth gives nothing. A batch-aware row allocator might still gain a few percent; not worth building before the larger items.

## Greedy identity across depths (open item from the night status)
spec 3 vs 8: 30 of 30 replies identical. spec 4 vs 8: 29 of 30; the exception is a 4-stream structured reply that differs in one near-tie token (`"FILE"` vs `"file"`). Speculation itself did not change the output. A batch window's row composition can move a near tie, plausibly through different expert tile configs (8-row vs 16-row) with different accumulation order. Batch-invariance across row counts is not guaranteed. Record it; it is not a rollback trigger.

## Where the next decode gains are
1. Glue kernels are the largest summed class (42% at 1 stream, 33% at 4) with about 600 launches per window. Earlier glue-fusion attempts were rejected (`patches-fuse`). Re-reading why is the first step; a new hypothesis is needed before any attempt.
2. Routed experts at 4 streams: measure bytes read per window (unique experts per visit across rows) under ncu to see whether the 16-row tile is bandwidth- or compute-limited. Grouped execution across rows is already in place.
3. Prefill interleaved into decode windows costs 4.9 ms/window at 4 streams. Checkpoint reuse (01/02) already removes most of it on repeated turns.
