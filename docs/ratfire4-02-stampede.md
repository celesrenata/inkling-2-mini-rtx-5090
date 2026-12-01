# RATFIRE Stampede P0.1-P3: parked-state restore, profiler, critical path, speculation (2026-11-30)
Branch `ratfire3-dspark-nvfp4` (local, unpublished). Engine `basalt-ratfire-pool` now = dkv4 + 0048-0053, store path
`/nix/store/q5vhxnhi63gi3ia8jndrkldpybz4488c-basalt-inkling2-ratfire-pool-0.5.7`. Production is still system-483 (engine
`...-ratfire-dkv4`); nothing deployed. All GPU runs on the private port 18177 with `inkling2-rtx` stopped, restored after.
Source tree of the patches: `/home/celes/ratfire3/src` on esnixi (commits on top of 0049).

## Patches added
| patch | what | tests |
|---|---|---|
| 0050 | `restore_image`: each stored running state is checked against the exact size `running_state(pos)` writes at its own position (live at the conversation's, each checkpoint at its own), not `running_bytes()` (the full ring capacity). On a mismatch the log names stored bytes, expected bytes, position and capacity (no content). The check stays. | A/B below |
| 0051 | content-free log lines: what a parked conversation takes to RAM, and what its image holds when restored (checkpoints, longest, match) | |
| 0052 | the shared checkpoint pool (`trim_check_pool`, all chains together) evicts by tier, then least recent use: periodic checkpoints inside a chain first, then turn ends, then a chain's longest, roots last. Logs when anything but a periodic checkpoint leaves. | `conv_cache_test` 4 new cases |
| 0053 | batch graph cache: room is made before an instantiate allocates (before the capture begins: destroying a graph during a thread-local capture invalidates it), the measured bytes are bounded by the graph's node count (`cudaMemGetInfo` is card-wide), an out-of-memory instantiate makes half the cache give way and retries at the composition's next window instead of marking it graphless for good | `batch_window_test` 4 new cases |

## P0.1 parked-session restoration (fixed)
Cause. `running_bytes()` is the full size of the running state: every sliding-window ring at its whole capacity, the
convolution rings, the DSpark rings. `running_state(pos)` saves only the cells positions up to `pos + one window` occupy
(`min(cap, pos + kWindowRows)` per ring, `ring_cells_for` in the drafter), so a checkpoint below the ring capacity (the
12-15-token system-prompt root, 2,048, ...) is smaller. Every parked image carries the root, so on system-483 every restore
of a parked conversation that kept its root failed and re-read the whole prompt. The live state at 258k (rings wrapped) had
the right size; its root checkpoint did not. Not an allocation-lifecycle fault; no variable-length format was needed: the
layout is determined by the position, and the check now uses exactly that.

Second cause found while testing (0052). Checkpoints of all conversations share one pool (`pool_most` = 2 x prompt-cache +
2 x slots = 60 here) evicted by plain recency. One fresh 225k prompt writes about 24 periodic checkpoints, so four of them
evicted another conversation's turn-end checkpoint without a log line, and its next turn re-read 250k tokens from the root.

Evidence (`results/ratfire4/park-ab/summary.txt`, tools `tools/ratfire4/park-ab.sh`, `park-restore.py`):
| run (5 agents x 96k cells, 3 turns, coding, pool capped by `--vram-reserve-mib 8192`) | size failures | restores | prompt tokens read | read time | TTFT p50 |
|---|---|---|---|---|---|
| system-483 engine (pool 373,554) | 28 | 0 | 3,010,599 | 204 s | 12.3 s |
| 0050, reconcile off (same pool 373,554) | 0 | 22 | 798,725 | 56 s | 6.2 s |
| 0050 (pool 412,872) | 0 | 34 | 534,313 | 39 s | 6.8 s |
| 0052 + `--conversation-cache-mib 32768` | 0 | 24 | 534,925 | 39 s | 0.7 s |
Identity (`park-restore.py`, fixed synthetic text, greedy, turn 1 alone, then fillers, then turn 2):
- 100k conversation parked to RAM by pool pressure, restored live in 226 ms: turn 2 hash `a5d03fc0ae649a51`, the same as the
  uninterrupted run (turn 2 1.14 s vs 0.41 s uninterrupted). system-483 on the same scenario: "another size", full re-read,
  7.5 s, and a different reply (`86ebb396...`: prefill-written cells differ from decode-written ones at floating point).
- 250k conversation, full pool, four 225k fillers: before 0052 turn 2 resumed from 15 tokens (24.7 s); with 0052 from the
  250,190-token turn checkpoint in 3.2 s, hash `dbb7860b14cd2bf0` = uninterrupted.
- Restore into another slot: the parked images come back into whichever slot the request gets (slots 2, 5 in the runs
  above). After unrelated sessions: yes (fillers ran in between). Under pool pressure: yes. NVFP4 drafter KV: yes (all runs).
  After intermediate checkpoints and speculative rollback: the images carry checkpoints and the running state of a session
  that decoded speculatively; the identical continuation covers it. Logits at the first divergence were not needed (no
  divergence in the deterministic runs).

Remaining re-read sources (not fixed, measured):
- Production log, system-483, 16 h of real traffic (`7d8d9b7ffc130ba5/engine.log`): lookups by source: none 385 (14.9M tokens
  read), checkpoint 1,010 (18.3M read, 3.6M reused), live 2,027 (21.6M reused). 778 slot conversations "displaced ... (dropped)":
  production runs with `conversationCacheMiB = 0`, so a slot reused by another conversation drops its own instead of parking
  it (`park_slot_on_reuse` needs the RAM tier). Enabling it is a host setting (module option `conversationCacheMiB`, host has
  ~98 GB available; a 100k NVFP4 conversation is ~1.2 GB).
- A live state that ends a few tokens past where the client's re-rendered history diverges (generation cut by max_tokens,
  or the server's split generation re-rendered differently) is not a prefix and falls back to checkpoints. A rollback of
  the live state by up to the ring margin would recover it; not implemented.

## P1 profiling restored
`nsys` 2026.3.2 and `ncu` 2026.3.1 are still in the store (cuda13.4 Nsight Systems / Compute, the paths
`tools/ratfire-prof-*.sh` used); they were only absent from PATH. GC roots added at `/root/prof/gcroots/{nsys,ncu}`. They work
with driver 620.70.06. No new CUDA stack, no desktop change. `RmProfilingAdminOnly=1`: ncu needs root.
New tooling: `tools/ratfire4/prof-serve.sh` (the private-port server with the engine under `nsys launch`, capture windows on
demand), `prof-run.sh` (load + capture + the window's draft log), `prof-critical.py` (wall-clock attribution, below).

## P1.1 critical path (pool engine with 0052, greedy, synthetic coding/hetero load)
Method: kernels traced per graph node. Summed kernel time overlaps (graph branches on ~30 streams, x1.3-1.6), so
`prof-critical.py` sweeps the timeline and splits each instant equally among the kernels running then: the shares add up
to the busy union (wall-clock GPU-busy time). "solo" = time when only that category runs. Windows = one graph launch.
Verify/decode windows (graph), share of window wall time:
| capture | window wall median | rows / committed per window | experts gate_up + down | attention (decode) | glue | dense Q8 | routing |
|---|---|---|---|---|---|---|---|
| 1 stream, 57k (`c1s57`) | 7.93 ms | 4.9 / 3.8 (solo) | 28.3 + 19.5 = 47.8% | 15.9% | 17.8% | 12.7% | 5.9% |
| 1 stream, 119k (`c1s119`) | 7.73 ms | 4.9 / 3.8 | 25.1 + 17.4 = 42.5% | 22.3% | 16.5% | 13.0% | 5.7% |
| 6 streams, 57k (`c6s57`) | 17.98 ms | 26.2 / 23.6 | 30.4 + 15.8 = 46.2% | 24.8% | 16.7% | 8.7% | 2.3% |
| 6 streams mixed (`c6mix`) | 12.84 ms | 16.3 / 13.0 | 35.9 + 19.8 = 55.7% | 13.3% | 16.5% | 10.1% | 3.4% |
Outside the windows: GPU idle 5-9% of each capture; the drafter runs as its own small graphs between solo windows (about
0.42 ms a window, 5% of single-stream time; inside batch windows otherwise). Graph misses: 21% of six-stream windows ran
eager (20.6 vs 18.0 ms median), about 2.5% of the time: not a top item. Cold prefill (eager, 1 stream 57k): prompt GEMMs 43%,
prompt attention 31%, glue 14% of prompt time.
Expert gate_up/down run mostly solo (their solo time is 85-97% of their share): they are the critical path. Glue's solo part is
about a third of its share (it overlaps); dense Q8 is mostly overlapped (solo 2-6% of window).

The three bottlenecks the next CUDA work must follow:
1. Routed experts (gate_up, down): 42-56% of verify-window wall time, on the critical path. (P5)
2. Decode attention: 13-25%, rising with depth and with slots (6 x 57k: 24.8%; `attn_nvfp4_d_kernel` alone 1,087 ms of 7.4 s busy). (P8)
3. Glue chain: a steady 16.5-17.8%, a third of it solo. (P6)
Dense Q8 projections (9-13%, mostly overlapped) come fourth; P7 waits.
Caveat: the load tool's synthetic text is easier to draft than real traffic (six-stream coding committed 0.90 tokens a row);
window composition and kernel shares are the engine's, the absolute tok/s are not real-traffic figures.

## P2 speculative statistics (CPU; `tools/ratfire4/spec-yield.py`, `spec-policy.py`)
Definitions: a window verifies T rows = 1 fed token + T-1 proposed drafts; a = accepted prefix (0..T-1); committed = a + 1
(the +1 is the target's correction at the first rejection, or its bonus token when all drafts were kept). chance[j] is the
drafter's own confidence, known at proposal time. Lookup (suffix) windows are counted apart.
RATFIRE 3 traces (16k, coding, `results/ratfire3/rest/c3`, `w2/c1`) and today's: batch windows kept/offered 0.74-0.76, accepted
prefix mean 2.3-2.6, committed per row 0.80-0.82. P(accept j | reached j): 0.75-0.78 at j=1, 0.85-0.93 after. 42-48% of batch
windows reject somewhere; 45-59% of those reject the first draft. Calibration: the drafter is overconfident in every bin
(0.98 -> 0.85, 0.85 -> 0.70, 0.60 -> 0.49; 0.999+ -> 0.97-0.98).
Cost models: solo window = 4.4-5.2 ms + 0.62 ms a row (fit on W lines); batch window = 7.35 ms + 0.138 ms a row + 1.26 ms a
slot (fit on 2,922 consecutive B windows of a fixed-depth and an adaptive run). A row is cheap next to the window.
Exploration run (`results/ratfire4/spec/x7*`): `BASALT_BATCH_SPEC_MIN=7` verifies every slot's whole DSpark block, so any depth
policy up to 7 is an exact counterfactual offline (the first k drafts' verdicts do not depend on later drafts).
Replayed on the held-out half (6 x 16k, coding + hetero):
| policy | committed/window | rows/window | committed per ms |
|---|---|---|---|
| verify all 7 | 20.63 | 38.7 | 1.093 |
| current rule (raw confidence, theta 0.5, min 1) | 19.63 | 24.5 | 1.161 |
| best found (raw, theta 0.4, min 1) | 19.95 | 26.0 | 1.166 (+0.4%) |
| calibrated confidence, best theta 0.2 | 19.87 | 25.7 | 1.164 |
| oracle depth (knows a) | | | 1.216 (+4.7%) |
| every draft kept (perfect drafter) | | | 2.071 (+78%) |
End-to-end, fixed depth 7 vs the adaptive rule: 670 vs 659 tok/s (coding), 829 vs 866 (hetero), noise. Solo windows: confidence
truncation 0-1%, oracle truncation +4-5%.
Reading: depth selection and confidence calibration are spent (at most +5% even with an oracle). The headroom is in what the
drafter proposes: the same windows with better drafts are worth up to +78%. Ranking of the mechanisms by realistic gain per unit
of target work: (1) better proposals from the same drafter (specialization, P4), (2) alternative branches (P3, unmeasured),
(3) calibration-adaptive depth (spent). Not done: splits by reasoning / tool loops / context depth / slot count from real
traffic; the traces carry no request kind and production runs without `--draft-log`. Recommended: run production with
`--draft-log` (content-free: counts and confidences) for a day.

## P3 tree verification: not started, data missing
What is known: a row costs 0.138 ms in a batch window (2% of a slot's share) and 0.62 ms in a solo one (8%); the fit is over
real compositions, so it already includes the routed-expert union growth of extra rows. A branch pays only at the position
the linear draft is rejected and only when the target's token there is the drafter's alternative. Model per solo window
(3.7 committed in ~7.8 ms): one alternative at the lowest-confidence position plus one continuation row costs +16%; it gains
P(rejection there) x q x ~1.5 tokens. With P(rejection there) ~0.3 it needs q > ~0.7 to break even in solo windows, q > ~0.4 in
batch windows.
Missing data, needed before any GPU work: q = how often the target's token at the first rejected position is the drafter's
rank-2 (rank-3) candidate, and the acceptance of the branch's continuation. Instrumentation: at `slot_window_end`, the rank of
the committed correction token in the drafter's distribution at that position, one integer per window in the B/W line
(content-free). Expert-union data is not needed separately (the cost fit covers it). Decision: tree verification is closed
unless that measurement shows q >= 0.5 at the rejected position.

## P1/P0 graph-cache memory safety (0053)
Findings: (1) eviction came after the new graph had allocated, so the card could pass the budget by one graph (<= 10 MiB);
(2) `cudaMemGetInfo` around the instantiate is card-wide, so another process's allocation or free is attributed to the graph
(a free in between made a graph count 1 MiB); (3) an instantiate out of memory marked its composition graphless forever;
(4) graphs are never destroyed in flight: every batch window syncs its stream before the next one starts. 0053 fixes 1-3. The
first 0053 build evicted during the capture and crashed the engine ("cudaStreamEndCapture: operation failed due to a
previous error during capture"); fixed by evicting before the capture begins. Validation: hetero 6 x 16k + 6 x 64k, 3 turns,
twice: 72/72 ok; near-capacity check 4 x 256 Ki cells (fill 0.985, ~258k tokens + 512 out): 4/4 ok, minimum 1,474 MiB free
(nvidia-smi). Paired A/B (system-483 engine vs pool + 0050-0053, private port, 2 turns, 2,048 out, A B B A): 1 stream 437, 443
vs 446, 498 tok/s; 6 streams 904, 892 vs 896, 931. No regression; differences inside the spread. These figures are not
comparable with the earlier 350/606 reference (different turns and output length).

## P4 drafter specialization proposal (CPU feasibility; no GPU training run)
Target frozen. DSpark drafter: 3 layers reading target visits 5, 23, 41 plus the final normed state (the tap: 4 x 2,304
values a token), 0.49 GiB on the GPU.
1. Data, collected during ordinary serving: an engine option samples one committed window in N per slot and copies its tap
   rows (4 x 2,304 fp32 -> stored bf16, 18.4 KB a token), the committed token ids and the target's top-20 logits (120 B) from
   the GPU into a pinned host ring; a writer thread appends to `/var/lib/inkling2-rtx/taps` (0700, local only). At N = 8 and 600
   tok/s that is ~1.4 MB/s of copies after the window's sync: no measurable cost expected (to be confirmed by an A/B).
2. Size: 2M training tokens (37 GB bf16), 0.25M development, 0.25M holdout, split by conversation, Menagerie coding traffic,
   no quality fixtures. About 2 days of production at the observed volume.
3. Order (smallest first, each gated on held-out acceptance): (a) confidence recalibration (per-position temperature; P2 says
   it is spent for depth, so only if the tree work needs it), (b) the feature projection (the drafter's input projection of the
   tap) adapted by KD on the target's top-20, (c) the Markov head, (d) LoRA rank 16 on the 3 drafter layers (~3M parameters).
4. Compute: the drafter forward+backward is about 1.8 GFLOP a token: 2M tokens x 3 epochs = 11 PFLOP. On the Apple GPU of the
   orchestrating Mac (MLX, ~5 TFLOPS sustained) about 1 h; on the 5090 minutes. Memory: LoRA + activations < 8 GB. CPU-only on
   esnixi: days, not recommended. The 5090 is not needed for training; it is needed once per candidate for an acceptance A/B.
5. Expected gain (geometric model over the 7-draft block): per-draft acceptance 0.75 -> 0.82 raises committed per window
   3.60 -> 4.40 (+22%) at about the same window cost; 0.75 -> 0.78: +9%. Break-even: training off the 5090 costs no serving time;
   one A/B evaluation costs ~10 min of the card.
6. Gate: held-out committed tokens per window and kept/offered, then the paired private-port A/B, then the greedy reply identity
   check (the target decides every token, so outputs cannot change; only speed can).

## P5-P8, P9: not started this session
P5 (expert kernel dataflow) is the first item on the measured critical path; P8 (decode attention, `attn_nvfp4_d_kernel`) second;
P6 (glue) third. P7 (dense Q8) waits: mostly overlapped. P9 adaptive prefill: prefill is 43% GEMM / 31% attention at 57k; the
4096 quantum stays the reference. Prompt-prefix invalidation: see "remaining re-read sources" above (displacement drops, tail
divergence).

## Deployment and routing (prepared, not done)
- Pool engine: `services.inkling2-rtx.profile = "nvfp4f6-6x256k-af6-pool"`, `ratfire.enginePackage = basalt-ratfire-pool` (now with
  0050-0053), recommended `conversationCacheMiB = 32768`. Rollback: system-483 (`nixos-rebuild switch --rollback`).
- OmniRoute (production instance, reached over the WireGuard tunnel; not reachable from this session): the ledger records combos
  `experimental/inkling` and `experimental/inkling-code` with `context_length` 163,840 and custom model `vllm/inkling-2-mini` with
  input 147,456 / output 16,384. Minimal correction: combos 262,144; custom model input 245,760 (262,144 - 16,384 output
  reservation), output 16,384. The engine's `/v1/models` already reports the per-request limit (`meta.n_ctx` = `--max-context`).
- What to advertise: maximum context per request 262,144 (input + output). Physical pool 1,081,296 positions when the engine
  started with ~13.1 GB free after the load (smaller if the desktop holds more VRAM at start). Six slots. Four full 262,144
  contexts fit at once arithmetically; six do not (about 180k each when all six are full). Capacity beyond the first request is
  dynamic: a long request may wait or park idle conversations to RAM.
