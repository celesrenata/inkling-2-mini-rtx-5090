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

## Two more qualification seeds (2001, 2002), code edit only (2026-11-30 ~10:45-11:05)
Native on live production (248 s + 234 s, no downtime); A-f6 in one window of 661 s (restored, verified). Raw: `results/ratfire2/af6-seeds/`.
| seed | native | A-f6 |
|---|---|---|
| 2000 | 30/30 | 29/30 |
| 2001 | 30/30 | 30/30 |
| 2002 | 30/30 | 30/30 |
| pooled (n=90, 20 distinct tasks) | 90/90 | 89/90 |
Paired: 1 worse, 0 better. Items with an unintended change: native 9, A-f6 8. 47 of 90 answers byte-identical to native.
Reading: on the code-edit qualification set A-f6 is within one item of native (-1.1 pp; with 1 discordant pair the exact test cannot separate them). A-mse's 3-of-30 on seed 2000 now looks partly like seed-2000 bad luck plus a slightly worse rule; A-mse was not rerun on 2001/2002. This clears the specific blocker that stopped A1M; it is not the formal three-seed qualification of the whole suite (toolcall was run on seed 2000 only for A-mse, not for A-f6).

## Tool-call qualification (seed 2000, full3 toolcall, 32K/128K, n=145; 2026-11-30 ~11:10-11:26)
A-f6 window 954 s (restored, verified); native reference is the seed-2000 run of doc 10 (live production). Raw: `results/ratfire2/af6-toolcall/`.
Native 86.2%, A-f6 86.2%; discordant 6 worse / 6 better. Gates (`compare --common-tests`): G1 +0.00 pp (lower -4.14) pass; G2 toolcall pass; finish=length pass; **S semantic tool-call validity +0.00 pp (CI -4.14..+4.14) pass**; instruction adherence +0.69 pp pass. The overall verdict prints INCONCLUSIVE only because the code-edit gate U has no items in a toolcall-only comparison; U is covered by the 90-item code-edit result above.

## A-f6 status
Code edit 89/90 vs 90/90 (3 seeds), tool calls equal at n=145 (all tool-call gates pass), wikitext KLD 0.0083 vs 0.0066, throughput equal or higher, 983,040 guaranteed positions (4 x 245,760) with the int8 drafter KV, checkpoint parity identical (A-mse run; same code path). Not run on A-f6: needle/crossfile (run on A-mse only: within 1.3 pp of native), the 256K needle (does not fit a 262,144 slot as built), four slots filled near 245k at once.
