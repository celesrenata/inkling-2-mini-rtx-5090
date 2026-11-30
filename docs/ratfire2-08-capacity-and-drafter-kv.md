# RATFIRE II: KV capacity and int8 drafter KV (2026-11-30 ~04:05-04:29 PST)

## Allocator readout (engine start probes, no requests; `results/ratfire2/kvprobe-{1,2}/`)
`basalt --serve --max-context C --kv nvfp4`, one slot; the engine reports the pool it builds. Same card, nothing else on it.
| pack | drafter KV | KV pool MiB | positions at --max-context 1,048,576 |
|---|---|---|---|
| native | fp16 | 10,597 | 773,324 |
| A-mse (1.78 GiB less experts) | fp16 | 12,421 | 907,673 |
| H3 (3.0 GiB less) | fp16 | 13,697 | 999,424 |
| A-mse | **int8 (0042)** | 12,421 | **1,048,576** (the request; the true ceiling is higher, not probed) |
- Measured density with fp16 drafter KV: 14.0 KiB a position (native) and 14.0 (A-mse), as the capacity model said (10 KiB target + 4 KiB drafter). A-mse's extra 1,824 MiB of pool gave 134,349 positions (model: 133k).
- `--max-context` above 1,048,576 refused to start for every pack (rc=1, 1,310,720 and 1,572,864): an engine limit, not memory. The pack metadata caps context at 1,048,576 (`max_position_embeddings`).
- Today's production (4 x 163,840 = 655,360) is configuration-limited: the native pool holds 773k.

## Patch 0042 `BASALT_DSPARK_KV=int8`
The engine already had an int8 drafter cache (int8 codes, fp16 scale per 64 values, 2 x (1,024 + 256) B a position = 2.5 KiB instead of 4 KiB) but used it only when the main KV is int8. 0042 decouples it: `Model::dspark_cache_int8()` = main int8 OR `BASALT_DSPARK_KV=int8`, used by both the pool sizing (`dspark_pool_bytes`) and the drafter init. Three files, 7 lines. Flake attr `basalt-ratfire-dkv` (ratfireSpec + 0042). Not FP8: int8 reuses existing tested kernels, which the brief prefers. Combined stride 12.5 KiB a position.

## Effect (A-mse pack, dkv engine, same fixtures, greedy)
| run | config | agg tok/s | decode tok/s | acceptance | outputs vs control |
|---|---|---|---|---|---|
| window 4, 16 Ki | fp16 drafter KV (control) | 348 / 327 / 588 / 644 | 430 | 0.670 | - |
| window 4, 16 Ki | int8 drafter KV | 349 / 321 / 590 / 645 | 430 | about 0.658 | 28 / 30 identical |
| window 5, 1x128Ki + 4x64Ki coding | fp16 (control) | 127 / 228 | 378 | 0.619 | - |
| window 5, 1x128Ki + 4x64Ki coding | int8 | 127 / 228 | 380 | about 0.635 | **10 / 10 identical** |
(The int8 rows' engine log also held the control's lines; acceptance for int8 alone is computed as the difference, 790 / 1,245 at long context.) Prompts reached 78,814 tokens.
- Target output unchanged within the known batch-composition noise, as speculative verification requires. Acceptance and speed unchanged within run-to-run noise at 16 Ki and up to 79k-token prompts.
- Not tested: prefix-restore and checkpoint parity with the int8 drafter cache (the save/restore path already supports int8 cells for int8 main KV), and contexts beyond 128 Ki.

## Capacity conclusion
A-mse + int8 drafter KV reaches the 1,048,576-position pool for ONE slot (four slots: 983,040, see the correction in doc 09) with all experts on the GPU, at KLD 0.0082 (native 0.0066), with no throughput loss measured. This is the first configuration meeting the primary capacity stretch target. Remaining before calling it usable: a 4 x 256 Ki allocation probe with `--parallel 4` (the probes above are one slot), long-context quality (truncation and retrieval at about 200k), checkpoint/prefix parity, and the targeted coding fixtures.
