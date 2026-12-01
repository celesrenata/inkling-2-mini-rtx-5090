# RATFIRE Scurry: native NVFP4 for the DSpark drafter (2026-11-30)
Target model and production configuration frozen (A-f6 pack, `basalt-ratfire-dkv`, profile `nvfp4f6-6x256k-af6`). Nothing deployed. Branch `ratfire3-dspark-nvfp4`; results under `results/ratfire3/` (`w1/` probes, `w2/` c1 c2, `rest/` c3 c4, parity, long context).
## What was built
| patch | what |
|---|---|
| 0043 `BASALT_DSPARK_KV=nvfp4` | the drafter's full-attention layer cache in NVFP4: E2M1 codes, an E4M3 scale per 16 values by the f6 rule (the target writer's rule, `kv4_scale_f6_lane16`), keys not rotated. Writers: the batched commit and block kernels (`store_kv_row`) and the shared `attn_qk_prepare` (new `KvInt8::f4_rule`, default unchanged for every other model). Reader: the existing `gqa_attn` NVFP4 decode path, which already had a head-width-128 instance; `gqa_window_attn(_segs)` no longer refuse it at 128. Pool sizing, backing, trim, park-to-RAM and checkpoint save/restore (format 12) follow the format. The sliding-window rings stay fp16. |
| 0044 `BASALT_DSPARK_W=f6` | the drafter's block products (q k v o gate up down) rounded Q8_0 -> NVFP4 planes with f6 scales instead of amax / 6 (`nvfp4p::from_q8(..., rule)`) |
| 0045 | tests: NVFP4 cache writes vs fp16 writes (`inkling2_dspark_parity`), NVFP4 window reader bitwise the fp16 path on the decoded cache, width-invariant, segments = solo calls (`gqa_window_parity`), and NVFP4 in its `--bench` |
Why the target's d1 reader is not reused: it is the target attention kernel (its 80-byte interleaved rows, rotated keys, its own softmax layout). The drafter reads through the generic `gqa_attn` decode kernel, which already decodes the same NVFP4 values; only the writer rule (f6) is shared with the target.
Note on "native drafter weights": the engine has always run the drafter's block products as NVFP4 (BF16 -> Q8_0 -> NVFP4 at load, amax / 6). "Native" below means that path; f6 changes only the scale rule, not the bytes (133 MiB either way).
## Correctness
- CPU tests 95/95. GPU: `inkling2_dspark_parity` 0 failures (NVFP4 writes: every written group within one code of the amax/6 or amax/4 scale, 43-46% took amax/4, 1-3 of 1024 groups picked the worse scale by float rounding of the fp16 reference); `gqa_window_parity` PASS (NVFP4: 14/14 windows bitwise the fp16 path on the decoded cache, 70/70 widths, 4/4 segments).
- Target verification untouched; greedy replies vs c1 (int8 drafter KV, same engine) on the 16 Ki fixtures: c2 40/42, c3 40/42, c4 38/42; every differing reply is a grammar-constrained struct reply choosing another JSON value (the known near-tie class; 28/30 when int8 drafter KV was introduced). At 230k: 4/4 identical. Production (N1-live) vs c1: 42/42.
- Seeded sampling is not reproducible on this engine even with one config (N1 vs c1: 4/6 identical), so it cannot test exactness; all sampled requests completed.
- Checkpoint restore (agent turn, 21,329 of 23,186 tokens restored on a fresh engine): IDENTICAL for int8 and NVFP4.
- Session isolation: per-agent canaries in every run, 0 foreign secrets; parity's swapped-scales segment check differs as it must.
## Capacity (engine readout, A-f6, all experts resident)
| | int8 drafter KV | NVFP4 drafter KV |
|---|---|---|
| drafter bytes / position | 2,112 (2.06 KiB; doc 08's "2.5 KiB" was an arithmetic slip) | 1,152 (1.125 KiB) |
| 6 x 262,144, probe (unit's geometry) | 958,416 | **1,042,020** (+8.7%) |
| 6 x 262,144, hand-run server | 943,716 | 1,022,358 |
| 4 x 262,144 | 983,040 | 1,048,576 (engine cap; the true pool is larger) |
- Six slots fall 6,556 positions (about 70 MiB) short of 1,048,576; four slots reach it.
- Live: four concurrent 254.3k-token sessions (about 1.017M positions) on six slots with NVFP4: 4/4 ok, no waits, no moves to RAM. The same with int8 cannot fit.
## Drafter and speed
| config | batch committed/window | batch kept/offered | solo committed/window | 6x16Ki coding / struct tok/s |
|---|---|---|---|---|
| c1 native W + int8 KV | 3.263 | 0.752 | 3.65 | 636 / 743 |
| c2 native W + NVFP4 KV | 3.238 | 0.749 | 3.59 | 613 / 753 |
| c3 f6 W + int8 KV | 3.269 | 0.755 | 3.49 | 676 / 685 |
| c4 f6 W + NVFP4 KV | 3.160 | 0.723 | 2.77 | 669 / 770 |
| c1 at 230k (4 sessions) | 3.299 | 0.614 | | |
| c2 at 230k | 3.238 | 0.594 | | |
Acceptance by proposal position (batch, kept given offered) 1..7: c1 0.76 0.79 0.77 0.77 0.70 0.70 0.62; c2 0.75 0.78 0.77 0.76 0.71 0.69 0.61. Throughput cells are 3-18 requests and move 5-15% between identical configs (N1-live vs c1); they do not separate the configs.
- Window attention (bench, 8 rows): 16k cells 49.1 us int8 / 49.2 nvfp4; 64k 186 / 143; 164k 399 / 386. NVFP4 halves the bytes but its per-8-value decode runs at about 500 GB/s, so it is no slower and only faster around 64k.
- f6 drafter weights: rel. L2 error of the block products vs BF16 9.53% -> 8.67%, but no acceptance gain (c3 = c1 within noise); combined with NVFP4 KV (c4) acceptance fell 3% batch and 24% solo in this run (unexplained, single run).
- SM120 Tensor Cores for the drafter: from the RATFIRE 03 nsys captures the drafter's own kernels are 4.2% (1 stream) and 4.9% (4 streams) of summed kernel time at 16 Ki, its block products 1.9-2.2%. Those products are bf16 MMA over NVFP4 weights read once (memory-bound at up to 64 rows); a block-scaled FP4 MMA would also need FP4 activations, and its ceiling is about 2% of kernel time. Not pursued.
## Recommendation
Candidate: c2 (`BASALT_DSPARK_KV=nvfp4`, native drafter weights), engine `basalt-ratfire-dkv4` (`y38klx14...`). +8.7% resident positions at six slots, target outputs in the known near-tie class, checkpoints identical, drafter acceptance -0.3% at 16 Ki and about -2% at 230k (small sample). Reject f6 drafter weights (no gain; c4 worse). It does not exceed 1,048,576 with six slots; four 254k sessions fit, four full 262,144 do not. Production unchanged; deploying c2 is one env value and the engine path in the profile, the user's decision.
## Deployed (2026-11-30 17:19 PST, user decision)
NixOS system-483 (`bqybd48a...-nixos-system-esnixi`): profile `nvfp4f6-6x256k-af6-dkv4`, `ratfire = "dkv4"`, engine `y38klx14...-basalt-inkling2-ratfire-dkv4`, host flake input `inkling2` -> `?ref=ratfire3&rev=e5b6667`. Unit diff against system-482: `BASALT_DSPARK_KV=int8` -> `nvfp4` and the engine path (the inkling2-candidate API wrapper rebuilt because the test-build recipe changed; same code). Readout after the switch: `KV pool: 11319 MiB, 1022358 positions across the 6 slots` (28.09 GiB free at start; the probe saw 28.12). Rollback: `nixos-rebuild switch --rollback` (system-482). Host config edits (`flake.nix`, `flake.lock`, `esnixi/inkling2-engine.nix`, `esnixi/vllm-proxy.nix`) are uncommitted in `nix-flakes-refactored`, backups in `/tmp/*.bak-rf3`.
