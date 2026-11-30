# RATFIRE II, GPU window 1 (2026-11-30 02:26-02:30 PST)

First run of the bounded-window lifecycle (`tools/ratfire2/window.sh`, `gpu-experiment.sh`). Results: `results/ratfire2/window-1/`.

## Time accounting
- Productive GPU window: 199 s (two swaps, two fixtures, restore). Restore: 7 s, verified healthy, engine path and model path equal to the recorded identity.
- Unplanned: two earlier launches of this window failed on bugs in my lifecycle script (variable clobbering; a benchmark labelled as an experiment while production was running). Each restored once (about 6 s of downtime each). Both are fixed; the start-limit preflight then correctly held the third attempt until older starts aged out.
- The N1 baseline ran on live production with no downtime.

## Results (same fixtures, greedy, run id `rf2win`, 3 turns, 16 Ki contexts)
| cell | N1 (production, live) tok/s | A-mse tok/s |
|---|---|---|
| 1x coding | 332 | 348 |
| 1x struct | 313 | 323 |
| 4x coding | 579 | 592 |
| 4x struct | 642 | 644 |
Engine done lines, generation phase only (decode excluding prefill): N1 394 tok/s, accepted 1,332 of 2,022 offered drafts (0.659); A-mse 433 tok/s, 1,510 of 2,251 (0.671). The generated text differs between the two, so these are not matched-work numbers; treat the +5% aggregate as indicative, not established.

**A-mse (all-NVFP4 experts, native dense, native drafter) loads on the unmodified production engine and its existing NVFP4 kernels, runs all four cells with 0 request errors, keeps drafter acceptance (0.671 vs 0.659), and frees 1.78 GiB of VRAM.** Not run: quality screening beyond the output comparison below.

**Output comparison, N1 vs A-mse (greedy, same prompts):** 9 of 30 requests are byte-identical; the other 21 diverge, usually within the first 30-300 characters (one structured reply at character 8). That shows A-mse is a different distribution, as expected from 8.3% weight error in layers 20-23. It does not say whether it is worse. Needs KLD against native (the earlier harness) and the targeted coding fixtures before any claim. A-amax6 has 14% more weight error than A-mse and was not run.

## G2 failed to run, for a reason unrelated to the pack
All requests: `inkling2 experts_gate_up: the experts' formats or shape`. The pack loaded (8.87 GiB experts, 1.14 GiB dense) but the production binary has no IQ expert kernels: they are in `patches-iq/0201-0202`, which exist only in the `basalt-iq` build and were never combined with the RATFIRE patches (0030-0041). Every IQ number so far came from an older engine. G0/G1/G2 need a combined IQ + RATFIRE build first (built off-GPU before the next window).

## Per-token expert bytes (CPU model, upper bound = every expert of a layer read)
Core layers 6-18 run 3 times, so a token makes 50 layer visits. Visit-weighted resident bytes: native 29.2 GiB, ISTA IQ3_S 19.7 GiB (-32%), all-NVFP4 27.3 GiB (-6%). Layers 20-23 are 14% of native's visit-weighted bytes. So A buys capacity (1.78 GiB) and about 6% bandwidth; only the IQ route can cut bytes a third, and only if its kernels reach comparable effective bandwidth.
