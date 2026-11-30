# RATFIRE II: A-f6, Four Over Six scale rule for the MXFP8 -> NVFP4 layers (2026-11-30 ~10:05-10:40 PST)

A-f6 = A-mse with layers 20-23 requantized with `--rule f6` (per 16-value block, best of the amax/6 and amax/4 scale codes by block squared error, the rule of the f6 KV writer, arXiv 2512.02010) instead of `mse` (best of four codes). Pack `ratfire2-A-f6-allnvfp4-dspark.basalt`, sha256 `1edb0b9a...f050e9`. Engine dkv, `BASALT_DSPARK_KV=int8`, 4 x 262,144. Raw: `results/ratfire2/af6/`.

| | native | A-mse (A1M) | A-f6 |
|---|---|---|---|
| weight rel. L2, layers 20-23 | 0 | 0.083 | 0.087 |
| wikitext KLD (100 chunks) | 0.00659 | 0.00817 | 0.00831 |
| top-1 | 96.47% | 96.01% | 96.00% |
| qualification code edit (seed 2000, n=30) | 30/30 | 27/30 | **29/30** |
| 16 Ki agg tok/s (1x coding / 1x struct / 4x coding / 4x struct) | 332 / 313 / 579 / 642 | 348 / 327 / 588 / 644 | 350 / 342 / 606 / 677 |
- f6 does not change KLD or top-1 (within noise of A-mse). The code-edit set improves from 3 failures to 1. The remaining failure (`looping`, wrong default not fixed, one unintended change) is one of A-mse's three. With n=30 the 29 vs 27 difference is not significant either way (2 discordant pairs).
- Only 15 of 30 code-edit answers are byte-identical to native (A-mse 17), so A-f6 is as far from native's text as A-mse; the better score may be luck of which answers changed.
- Speed: the 4x struct cell is 5% above native, inside run-to-run noise for that cell; no loss.

## Time accounting
Two lost restarts this step (82 s and 18 s of downtime): a pack copy dropped by an ssh timeout and a KLD window that started before the pack existed. Fixed: `quality-window.sh` checks every pack file before stopping production, and the window drivers retry ssh connection failures (exit 255 only). Productive windows: code edit 442 s, KLD 149 s.

## Reading
A-f6 is at least as good as A-mse and is the better A variant to carry forward, but neither KLD nor this sample shows it equal to native on code edits. Settling that needs a second qualification seed (native on live production, no downtime; A-f6 about 8 min of window for code edit alone).
