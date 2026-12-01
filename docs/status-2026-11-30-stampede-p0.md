# Project Inkling, RATFIRE Stampede: status for the orchestrating model (2026-11-30 ~18:45 PST)
Supersedes nothing about what runs; adds P0 evidence on top of `docs/status-2026-11-30-ratfire3.md`. Repo branch `ratfire3-dspark-nvfp4`, commit after `fbd29b5` (local, unpublished). Details: `docs/ratfire4-01-million-positions.md`; raw data: `results/ratfire4/` and `results/ratfire4/raw/`.

## 0. State
- Production: NixOS system-483, `inkling2-rtx` active on 127.0.0.1:18081, profile `nvfp4f6-6x256k-af6-dkv4`, KV pool 11,319 MiB = 1,022,358 positions. Rollback system-482. Nothing deployed this session.
- Ready, not deployed: engine `basalt-ratfire-pool` (`/nix/store/9z9qjj7y33q49mkzjg134dc0zcdl3cjq-basalt-inkling2-ratfire-pool-0.5.7`, patches 0048+0049 on dkv4), profile `nvfp4f6-6x256k-af6-pool` in `nix/module.nix`. KV pool 11,767 MiB = 1,081,296 positions, four whole 262,144 slots fit. Deploying is a user decision.
- Build/test loop that works: edit `/home/celes/ratfire3/src` (git tree of patched Basalt) on esnixi, commit, `git format-patch` into `patches/`, add to `nix/kivi.nix`, rsync repo to `/home/celes/ratfire3/repo`, `nix build "path:.#<attr>"` (builds on gremlin-1, about 2 min). Run engines with `/root/rf3-serve.sh` (port 18081) or `/root/rf4-serve.sh` (port 18177, private; 18099 is another service, leave it). Engine paths must be nix store paths (user `vllm` cannot read /home/celes).
- While an experimental server runs on 18081, OmniRoute clients send real 80k-token requests to it and pollute probes. Use 18177 for clean runs (`tools/ratfire4/ab-private.sh`, ssh tunnel `-L 18177:127.0.0.1:18177`).
- Patches added: 0046/0047 diagnostic cudaMalloc + graph-instantiate trace (`BASALT_MEM_TRACE=1`, build attr `basalt-ratfire-memtrace`, not for production), 0048 `reconcile_pool`, 0049 graph cache byte budget.

## 1. Profiling data collected this session (memory only; no kernel profile was taken)
Source: `results/ratfire4/raw/cudamalloc-trace-init.txt` (808 `cudaMalloc` calls during load, with traced total and free MiB after each), `graph-instantiate-trace.txt`, two nvidia-smi 0.5 s series.
### 1a. Device allocations by call site at load (MiB, 6 slots, A-f6 pack, NVFP4 drafter KV)
| site | n | MiB | what |
|---|---|---|---|
| model.cpp:271 | 194 | 1,192 | dense weights |
| prompt.cpp:397 | 1 | 991 | prompt arena, chunk 4096 (attention buffers overlaid by the experts') |
| session.cpp:365 | 6 | 627 | slots' own rings and state (104.4 each) |
| dspark.cpp:125 | 93 | 521 | drafter weights |
| model.cpp:1005 | 1 | 467 | lm_head q8_planes temp, freed at once |
| session.cpp:177 | 46 | 384 | decode scratch (220) + drafter tap (144) + small |
| checkpoint_transfer.cpp:121 | 1 | 113 | deferred-checkpoint device copy |
| dspark.cpp:1070 / 476 | 33 / 6 | 97 / 53 | drafter batch / drafter slot rings |
| sampler.cu:1532 | 1 | 37 | wide sampler list |
| model.cpp:189,214,975 | | 32, 27, 20 | misc weights, temp |
| mmq_host.cu:82 | 1 | 11 | MMQ fixup |
Not seen by `cudaMalloc`: experts 12.84 GiB and the KV pool (virtual memory maps), graph memory, CUDA context, modules. Free at plan 28,765 MiB (cuda basis); experts map in 24 steps of 548 MiB.
Planned (system-483): spare 1,024 + kSharedFixed 896 + prompt 1,023 + tap 144+32 + sampler 37 + graphs 384 + slots 754. Actual of the same items: about 1,600 + 679 slots, graphs lazy. Over-plan about 1.2 GiB at a full pool (nvidia-smi basis, which shows 300-450 MiB more free than cudaMemGetInfo).
### 1b. Batch graphs (6-slot hetero run, 1,949 batch windows, 97 instantiations, so about 95% hit rate)
Nodes 737-830 a graph. Device bytes per instantiate 2-10 MiB in 2 MiB steps, mean 4.78, total 464 MiB. Likely kernel-parameter storage (about 6 KiB a node).
### 1c. GPU memory under load (nvidia-smi basis, total 32,607 MiB, desktop about 971 MiB)
- system-483, 6 x 167.8k tokens (1.007M of 1.022M backed): peak 30,243 used, min free 2,364.
- pool engine, 4 x 258.3k tokens (about 1.033M of 1.081M backed): peak 30,357 used, min free 2,250.
### 1d. Throughput, offline paired (private port, greedy, coding, 16 Ki, order A B B A, aggregate tok/s)
1 stream: reference 347/350, pool 332/388. 6 streams: reference 596/623, pool 596/617. Spread within an engine 12% (1 stream) and 4.5% (6 streams). Earlier hetero 6 x 64 Ki on the shared port: reference 398/429, pool 437/421. No difference between engines. Single stream stays about 350 tok/s, short of 400-500.
### 1e. Prompt-read rates seen in engine logs (tok/s, includes attention cost rising with depth)
About 18,300 at 10k, 15,900 at 74-84k, 13,200 at 168k, 11,000 at 258k.
### 1f. Pool pressure behaviour
At 258k with the 1,022k pool the fourth session waits and idle conversations of 83k-258k tokens leave VRAM to RAM (1.1-5.6 GiB each, 0.3-1.5 s). The pool engine holds four 258k sessions without waiting for them, but other clients' parked conversations still move out.

## 2. Older profile still the best available (RATFIRE 03 nsys, 16 Ki, ms per window; summed kernel time overlaps x1.3-1.5; pre-dkv4)
| class | 1 stream | 4 streams |
|---|---|---|
| per-visit glue | 5.59 | 8.74 |
| experts gate_up | 2.80 | 7.39 |
| experts down | 2.29 | 3.88 |
| dense Q8 projections | 1.77 | 2.32 |
| attention reads | 0.87 | 1.59 |
| prefill interleaved | 1.56 | 4.91 |
Drafter 4.2% / 4.9% of kernel time. Experts at 4 streams 59-67% of DRAM peak, SM 15%, 23 KB shared memory a CTA caps occupancy. Speculation: about 3.24 committed tokens per window at 16 Ki, 0.749 kept/offered (0.594 at 230k). P1 (refresh on system-483) is not done: no nsys/ncu on esnixi (`which nsys ncu` fails here; `tools/ratfire-prof-*.sh` and `ratfire-ncu-up.sh` are how earlier runs did it, check they still resolve a profiler).
Draft logs usable for P2 without GPU: `results/ratfire3/**/*.draft`, `*.draft.batch` (batch line: `B <ms> <slots?> ...`; format in patch 0039 and `tools/ratfire3/draft-stats.py`).

## 3. Open findings
1. Pre-existing on system-483: `restoring a parked conversation failed (its running state has another size)` after a pool-pressure park; the whole prompt is re-read (24 s at 258k). Source `restore_image`, `src/program/serve/session_engine.cpp:921-927`, compares `state_a.size()` with `session().running_bytes()`. Not diagnosed.
2. Pool size depends on desktop VRAM at engine start (Scurry's module comment says 1,042,020 for the same config; status doc says 1,022,358).
3. Ideas not yet tried for more VRAM: prompt arena 991 MiB at chunk 4096 is the largest item; deferred-checkpoint copy 113 MiB could be chunked; graph size follows kernel parameter blocks.
4. OmniRoute still unchecked for the 163,840 vs 262,144 advertisement.

## 4. Suggested next order
P1 profile on system-483 (needs a profiler), P2 rejection statistics from existing draft logs (CPU only), then P3 tree-verification cost model from routing traces, P5/P6 only after P1 names the critical path. Deployment of the pool engine and any multi-hour GPU campaign need the user.
