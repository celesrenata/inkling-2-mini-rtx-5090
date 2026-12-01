# RATFIRE Stampede P0: past one million resident KV positions (2026-11-30)
Engine `basalt-ratfire-pool` = ratfire-dkv4 + 0048 + 0049 (`nix/kivi.nix`, store path `/nix/store/9z9qjj7y...-basalt-inkling2-ratfire-pool-0.5.7`). Diagnostic engine `basalt-ratfire-memtrace` (0046, 0047) is not for production. Profile `nvfp4f6-6x256k-af6-pool` is prepared in `nix/module.nix` and not deployed. Production still runs system-483.

## Result
| engine | KV pool | positions, six slots | slots that can each hold 262,144 at once | measured |
|---|---|---|---|---|
| system-483 (dkv4) | 11,319 MiB | 1,022,358 | fewer than 4 (the reference probe waited at the fourth) | reference run below |
| dkv4 + 0048 | 11,511 MiB | 1,042,020 | 3 (1,042,020 / 262,144 = 3.97: four complete independent 262,144-position contexts do not fit; corrected 2026-11-30) | not run past the readout |
| **dkv4 + 0048 + 0049 (pool)** | **11,767 MiB** | **1,081,296** | **4 arithmetically** (4 x 262,144 = 1,048,576 <= 1,081,296) | executed: four sessions of about 258,300 input tokens plus up to 512 output, 4/4 ok, errors 0 (not the exact 262,144 edge) |
Target 1,048,576 exceeded by 32,720 positions (about 360 MiB). The physical pool is not a constant: it is sized from the card's free memory when the engine starts, so a desktop holding more VRAM at that moment gives a smaller pool (the 0050-0053 engine read 1,081,296 again on 2026-11-30 at 13,129 MiB free after the load). The pool is sized from 28.09 GiB free at the plan; the figure moves with what the desktop holds when the engine starts (Scurry's module comment records 1,042,020 from a start with more free memory for the same reason).

## Where the memory is (measured with `BASALT_MEM_TRACE=1`, patches 0046/0047, one `cudaMalloc` log line per call site)
Device bytes allocated by the engine after the plan (MiB), against what the plan counted:
| item | actual | planned | note |
|---|---|---|---|
| prompt arena (`prompt.cpp:397`, chunk 4096; experts' buffers already overlay the attention's) | 991 | 1,023 (`prompt_bytes`) | accurate |
| decode scratch, row buffers, expert scratch (`session.cpp:177`) without the drafter tap | 220 | inside `kSharedFixed` 896 | |
| drafter tap (`session.cpp:177`) | 144 | 144 + 32 | |
| drafter batch (`dspark.cpp:1070`) | 86 | inside `kSharedFixed` | |
| wide sampler list | 37 | 37 | |
| deferred-checkpoint device copy (`checkpoint_transfer.cpp:121`, made after the load) | 113 | none | |
| slots' own (6 x (104.4 + 8.8)) | 679 | 754 | |
| batch window graphs | 2-10 MiB each, 4.8 mean, 737-830 nodes | 3 MiB x 128 = 384 | real worst case is 128 x 4.8 = 614 |
| lm_head q8_planes temp (`model.cpp:1005`) | 467, freed in the same call | none | transient, before the pool |
Planned shared + spare was 3.46 GiB; actual allocations after the plan are about 1.6 GiB + slots 0.66 GiB, plus graphs and the late copy. Not counted by `cudaMalloc`: experts (virtual memory, 12.84 GiB), the KV pool (virtual memory), graph instantiate memory (measured separately by 0047), the CUDA context and kernel modules.
Host memory: the 8,192 MiB checkpoint pool is pinned host RAM and is not in any figure above.

## What the pool probe showed (nvidia-smi basis, which reports about 300-450 MiB more free than `cudaMemGetInfo`)
- System-483, six sessions of 167,800 tokens (1.007M of 1.022M positions backed): peak 30,243 MiB used, minimum 2,364 MiB free (the desktop was 971 MiB of that). Fully backed this is about 2.2 GiB free, 1.2 GiB above the 1,024 MiB spare the plan thought it kept.
- Pool engine, four sessions of 258,300 tokens (1.033M backed): peak 30,357 MiB used, minimum 2,250 MiB free, with about 0.4 GiB of the 11,767 MiB pool still unbacked. Fully backed: about 1.8 GiB free.

## What changed
- 0048 `InklingModel::reconcile_pool` (called from `attach`, after the sessions are prepared): budget = mapped bytes + free bytes - keep, with keep = spare (1,024 MiB, or `--vram-reserve-mib`) + graph budget + late buffers 192 MiB (the 113 MiB checkpoint copy plus modules). It replaces the plan's constant estimate with the card's real reading, in either direction. Single card with every expert resident only; `BASALT_POOL_RECONCILE=0` keeps the plan's budget. It logs `KV pool re-sized after the load` and a new `KV pool:` line that also says how many slots can hold the whole context at once.
- 0049 the batch graph cache (`GraphLru`) has a byte budget (`kBatchGraphBudgetBytes` = 384 MiB, the same number the plan reserved). Each graph's size is read from the card's free memory around `CapturedGraph::end`; past the budget the least recently used graphs go. The plan now reserves a real byte cap, not 128 x 3 MiB. A hetero six-stream run instantiated 97 graphs (464 MiB), so a mixed workload evicts a few; the paired run below shows no loss.
- The spare is unchanged at 1,024 MiB. The worst case (graphs at their budget, the checkpoint copy and the pool full) leaves 1,024 MiB free on the engine's own reading. Typical use leaves about 1.4 GiB. The grow path already refuses a pool grow the card cannot back (`ensure_positions`).

## Paired check: hetero six streams, 6 x 64 Ki cell, 3 turns each, 400 tokens, greedy (host also served other clients' requests)
Order A B B A, A = system-483 engine, B = pool engine; aggregate tok/s: A 398, B 437, B 421, A 429. A mean 413, B mean 429. The spread inside A is 8%, larger than the A/B difference, so this shows no regression and nothing more.

## Findings that are not P0 results
- `restoring a parked conversation failed (its running state has another size); reading the prompt from the start` appears on system-483 as well whenever the pool is short and an idle conversation leaves VRAM (reference run: 5 times in one four-session probe). The restore then re-reads the whole prompt (about 24 s at 258k). Fixed in patch 0050 (see `docs/ratfire4-02-stampede.md`): the check compared each stored state with the full ring capacity, while a state saved at an early position (a checkpoint at 12, 15, 2,048 tokens) is smaller.
- Scurry's "no waits" result at 254k came from a pool that held four sessions with room to spare; at 258k with other parked conversations the system-483 pool is 3.97 sessions short and waits. The pool engine does not wait for four 258k sessions.
- The host's OmniRoute clients send real 80k-token requests to port 18081 while an experimental server runs there, so a probe shares the pool with them. Idle conversations of those clients were parked to RAM as designed.

## Not done in P0
Single-request quality at depth is not claimed. The 4 x 262,144 case was run at 258,300-token prompts + 512 output, not at the exact 262,144 edge. Deployment (NixOS profile `nvfp4f6-6x256k-af6-pool`, engine `basalt-ratfire-pool`) waits for your decision.

## Offline paired benchmark (private port 18177, no OmniRoute traffic, greedy, coding, 16 Ki fixtures, order A B B A)
A = system-483 engine, B = pool engine; aggregate tok/s.
| cell | A | B | A mean | B mean |
|---|---|---|---|---|
| 1 stream | 347, 350 | 332, 388 | 349 | 360 |
| 6 streams | 596, 623 | 596, 617 | 610 | 606 |
Spread within one engine: 1 stream 12%, 6 streams 4.5%. The A/B differences (+3%, -0.7%) are inside it: no measurable change, as expected since only the pool size and graph budget differ.
