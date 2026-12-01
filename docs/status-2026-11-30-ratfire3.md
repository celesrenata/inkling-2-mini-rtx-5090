# Project Inkling, RATFIRE Scurry: status for the orchestrating model (2026-11-30 ~17:30 PST)

> **Experimental/historical.** The Scurry changes described here were not deployed. Production remains on the RATFIRE II A-f6 configuration documented in [`status-2026-11-30-ratfire2.md`](status-2026-11-30-ratfire2.md).

Supersedes `docs/status-2026-11-30-ratfire2.md` only as an experiment log, not as production guidance. Evidence: `docs/ratfire3-01-dspark-nvfp4.md`, `results/ratfire3/`. Repo branch `ratfire3-dspark-nvfp4` (local, also on the host checkout as `ratfire3`; not on GitHub).

The host is the user's home computer (esnixi, RTX 5090 32 GiB, also runs the Hyprland desktop). There is no production SLA: experiments may stop the service directly. The old window tooling (idle guard, start-limit checks) is not wanted; run servers by hand with `tools/ratfire3/serve.sh` (service stopped once, `systemctl start inkling2-rtx` at the end).

## 1. What the Scurry experiment ran
The following describes the experimental service process used for this branch, not production. It must not be confused with the deployed RATFIRE II service.

- NixOS system-483. `inkling2-rtx`, 127.0.0.1:18081, model id `inkling-2-mini`, profile `nvfp4f6-6x256k-af6-dkv4`.
- Pack `ratfire2-A-f6-allnvfp4-dspark.basalt` (A-f6: native NVFP4 experts in layers 0-19, layers 20-23 MXFP8 -> NVFP4 with the f6 rule, native dense, head and DSpark drafter).
- Engine `basalt-ratfire-dkv4` (`/nix/store/y38klx14...`) = ratfire-spec + 0042 + 0043 + 0044. Env: `BASALT_DSPARK_KV=nvfp4`, NVFP4 main KV writer f6 / reader d1, FP8 prompt attention, quantum 4096, checkpoints stride 2048 / msg 2 / slot-all, `BASALT_XT_U=3`, batch spec 1..7. `--parallel 6 --max-context 262144 --prompt-cache 24 --checkpoint-pool-mib 8192`.
- Readout: `card plan: 28.09 GiB free; experts 12.84 GiB, the slots' own 0.74 GiB (125.7 MiB each), shared and spare 3.46 GiB`; `KV pool: 11319 MiB, 1022358 positions across the 6 slots (170393 a slot when all are full)`. Before today: 958,416.
- Rollback: `nixos-rebuild switch --rollback` (system-482, int8 drafter KV). Host config edits are uncommitted in `nix-flakes-refactored` (it also holds unrelated uncommitted work).

## 2. Done today (RATFIRE Scurry)
- Patch 0043 `BASALT_DSPARK_KV=nvfp4`: drafter full-attention cache in NVFP4 (E2M1 + E4M3 per 16, f6 scale rule), 1,152 B a position instead of int8's 2,112 B. Reuses the generic `gqa_attn` NVFP4 reader (head width 128). Covers pool sizing, park-to-RAM and checkpoints.
- Patch 0044 `BASALT_DSPARK_W=f6`: drafter block products rounded with f6. Weight error 9.5% -> 8.7%, no acceptance gain; with NVFP4 KV it was worse. Rejected, left off.
- Patch 0045: GPU parity tests for both (pass). CPU tests 95/95.
- Measured, NVFP4 vs int8 drafter KV (same engine, 16 Ki fixtures): committed tokens/window 3.24 vs 3.26, drafts kept/offered 0.749 vs 0.752; at 230k context 0.594 vs 0.614. Greedy replies 40/42 identical (differences are grammar-constrained JSON near-ties, the known class; logprobs not checked). Checkpoint restore identical. No cross-session canary leaks. Four concurrent 254k-token sessions fit with no waits or RAM moves. Throughput within noise.
- Finding: the int8 drafter KV was 2.06 KiB a position, not 2.5 KiB (doc ratfire2-08 slip).

## 3. Throughput now (16 Ki fixtures, greedy, aggregate tok/s, noisy: 5-15% between identical runs)
1 stream: coding 350-378, struct 266-341. 6 concurrent: coding 613-676, struct 685-770. Single-stream decode phase about 395-433 tok/s. Targets not met: 400-500 single stream end to end, 1,000 aggregate.

## 4. Where GPU time goes (RATFIRE 03 nsys, 16 Ki, ms per window; summed kernel time overlaps x1.3-1.5)
| class | 1 stream | 4 streams |
|---|---|---|
| per-visit glue (mix_norm, prepare, attn_combine, post_attn, ctrl_*, router, read-ahead) | 5.59 | 8.74 |
| routed experts gate_up | 2.80 | 7.39 |
| routed experts down | 2.29 | 3.88 |
| dense Q8 projections | 1.77 | 2.32 |
| attention reads | 0.87 | 1.59 |
| prefill interleaved | 1.56 | 4.91 |
Drafter (all its own kernels): 4.2% / 4.9% of kernel time; its block products 1.9-2.2%.
Experts at 4 streams: memory-bound, 59-67% of DRAM peak, SM 15%, occupancy capped by 23 KB shared memory a CTA (RATFIRE 04 ncu). Estimate: 85% of peak would make the window about 8% faster; needs a new kernel design.

## 5. Tested and rejected (do not repeat without a new hypothesis)
Glue fusion INK_FUSE bits 1/2 (exact, no gain); MXFP8 multi-chunk stages (<0.5%); deeper batch drafts beyond 1..7 bounds; GSQ-RCO IQ3_S packs and IQ/NVFP4 hybrids (worse KLD and slower); `mse` scale rule for the MXFP8 -> NVFP4 layers; f6 drafter weights (today); Tensor Core FP4 for the drafter (ceiling about 2% of kernel time; today).

## 6. Open levers to speed things up
1. More committed tokens per window (each window reads the experts once): drafter acceptance is about 0.75 per offered draft at 16 Ki and about 0.6 at 230k. Options: tree verification (not investigated), drafter fine-tuning by self-distillation on target outputs (hours of GPU, needs a decision), smarter batch draft depth. Highest ceiling.
2. Expert kernel redesign for DRAM efficiency (67% -> 85% of peak, about +8% est.), or fewer distinct experts per window.
3. Dense Q8 projections (1.8-2.3 ms/window): not yet tried as NVFP4/FP8 window gemm; check quality.
4. Glue chain (5.6-8.7 ms/window, the largest class): fusion of three controller kernels failed; the cost is the dependency chain inside the graph. Needs a different idea (fewer visits' kernels, wider kernels).
5. Long context: the drafter's NVFP4 window attention decodes at about 500 GB/s effective (int8 about 900); no slower than int8 but leaves bandwidth unused. Target attention at long context not profiled since RATFIRE 03.
6. Unexplained: f6 weights + NVFP4 KV (c4) lost 3% batch / 24% solo acceptance in one run, while each alone matched baseline.

## 7. VRAM inside our engine (trim to grow the KV pool; desktop processes, about 0.65 GiB, are out of scope)
Goal: 1,048,576 resident positions with six slots needs about 286 MiB more pool (26,218 positions x about 11.2 KiB). Every 100 MiB of pool is about 9,200 positions.
| item | size | source / note |
|---|---|---|
| card spare `kCardSpare` | 1,024 MiB | `model.cpp:55`; overridable with `--vram-reserve-mib`; real need not measured |
| `kSharedFixed` (row buffers, expert scratch, batch logits) | 896 MiB | `model.cpp:52`, a fixed constant, not sized from the configuration |
| prompt buffers `prompt_bytes(g)`, drafter tap + 32 MiB, wide sampler | rest of the 3.46 GiB "shared and spare" | `shared_bytes`, `model.cpp:142` |
| batch window graphs | 3 MiB x `BatchShared::kGraphs` | `kBatchGraphBytes` |
| slots' own | 125.7 MiB x 6 = 0.74 GiB | mostly the target's sliding-window rings; drafter rings fp16 (about 9 MB a slot) |
| drafter weights on GPU | 0.49 GiB | NVFP4 block products 133 MiB; Q8_0 context projections kept twice (Q8_0 blocks for the prompt path and Q8 planes for decode, about 15 MB duplicated); the head screen's 2-bit copies and fold; 102 MB token rows already in host RAM |
| experts | 12.84 GiB | all resident (requirement) |
| checkpoint pool 8,192 MiB | host RAM | not VRAM |
Suggested first step: measure actual peak use of the reserved items (cudaMemGetInfo at steady state under 6-slot load with long prompts; `nvidia-smi` shows basalt at about 19.5 GiB with the pool partly backed) before shrinking `kCardSpare` or `kSharedFixed`.

## 8. Other open items
OmniRoute still publishes 163,840 for Inkling (not rechecked since the 262,144 change); host config and this repo unpublished; full three-seed qualification of A-f6 not run; needle at 256K not run.
