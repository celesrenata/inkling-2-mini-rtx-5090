# Project Inkling, Phase III (Operation RATFIRE): historical status (2026-11-30 ~02:40 PST)

> **Superseded production snapshot.** RATFIRE II is the current production record: see [`status-2026-11-30-ratfire2.md`](status-2026-11-30-ratfire2.md). This document records the earlier runtime-drop-in configuration and must not be used as the current deployment procedure.

Supersedes `docs/status-2026-11-29-night.md` for engine performance. Detailed evidence: `docs/ratfire-01-recon.md` to `docs/ratfire-07-mxfp8-and-drafter.md`, results under `results/ratfire-*`. Local repo `main` is 106 commits ahead of origin, not pushed. 24 of those are RATFIRE commits (`2611a8e`..this one).

## 1. What production runs now
- Host esnixi (192.168.133.3). `inkling2-rtx.service` active on 127.0.0.1:18081 (tunnel proxy 192.168.133.3:18081); `qwen27b.service` installed and stopped. Model id `inkling-2-mini`, window 163,840 a slot, 4 slots.
- **Frozen base kept:** official NVFP4/MXFP8 pack, `--kv nvfp4`, writer f6, reader d1, FP8 prompt attention, DSpark, prompt quantum 4,096, parking off, GPU lease.
- **RATFIRE settings, through a runtime drop-in** `/run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf` (written by `tools/ratfire-set.sh`):
  - engine `--engine-bin /nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7/bin/basalt` (flake attr `basalt-ratfire-spec` = frozen candidate + patches 0036, 0037, 0039, 0041 on top of 0030-0032)
  - `--prompt-cache 24 --checkpoint-pool-mib 8192` (56 checkpoints x 112.9 MiB, 6.4 GB page-locked)
  - `BASALT_CKPT_STRIDE=2048 BASALT_CKPT_MSG=2 BASALT_CKPT_MSG_IDS=200000,200001,200002,200003 BASALT_CKPT_SLOT_ALL=1 BASALT_XT_U=3 BASALT_BATCH_SPEC_MIN=1 BASALT_BATCH_SPEC_MAX=7`
- **Not persistent:** the drop-in lives in /run. A reboot returns to the frozen configuration (`inkling2-candidate`). Rollback now: delete the drop-in, `systemctl daemon-reload`, `systemctl restart inkling2-rtx`. The NixOS module has not been updated, and the host flake still points at `/home/celes/inkling-repo-p2`.

## 2. Accomplished
### Checkpoint gap (P1, largest win)
- **Mechanism** (doc 01): an Inkling checkpoint is the sliding-window and convolution rings (112.9 MiB); full-attention KV stays in the slot's cells by position. Rings can be saved only at read boundaries. Checkpoints existed only at the system prompt root and at the end of each prompt, so a turn that diverged before the previous end re-read from the root (live: 4,704 tokens re-read with 18,996 matching).
- **0030 `BASALT_CKPT_STRIDE`**: checkpoint at absolute multiples of N tokens during a read. Greedy cached vs cold identical; a 40,899-token divergent prompt re-read 1,987 tokens instead of 40,899 (128 ms vs 2,063 ms). About 10 ms a checkpoint on cold reads. (`--prompt-cache-every` exists only for qwen4exp; Inkling refuses it.)
- **0031 `BASALT_CKPT_MSG`**: checkpoint before each of the last K message-start tokens (Inkling's turn checkpoint is at the last token, so the last message's start was never a checkpoint). Resume landed 17 tokens before a rewritten `<environment_details>` divergence; identical output.
- **0032 `BASALT_CKPT_SLOT_ALL`**: batch slots 1-3 kept only their root and longest checkpoint (`select_slot_checkpoints`, and `slot_turn_checkpoint` replaced the longest), so every stride and message checkpoint was lost outside slot 0. Now a slot keeps all of them; the shared pool trims. 4x16Ki coding: reuse 23% -> 78%, aggregate 397 -> 534 tok/s (+35%), TTFT p50 0.80 -> 0.21 s, 12/12 greedy replies identical, no foreign secrets in canary runs.

### Expert kernels (P4/P5)
- Profiles (doc 03/04): GPU 90-94% busy, launch gaps negligible, all slots already batched in one weight pass. Routed experts are memory-bound (gate_up 67% DRAM peak, 15% SM at 4 streams).
- Byte accounting (doc 06): the grid is a host upper bound; real tiles are about 39 experts a call at 4 streams. Empty blocks cost nothing (0035 grid-stride loop: rejected, no change).
- Microbenchmark (`tools/ratfire-xt-pattern/bench.cu`): contiguous reads 1,599 GB/s; the kernel's 72 B pieces at a 1,296 B row stride 1,044 GB/s. Load width is irrelevant; run length is everything.
- **0037 `BASALT_XT_U=3`**: NVFP4 8- and 16-entry tiles stage three 128-value chunks (216 contiguous bytes a row); products still in K order, every entry's bits unchanged (parity identical line for line). Expert time per gate_up+down 160-163 -> 131 us (-19%); end to end 1x coding +5%, 4x coding +5%, 4x struct +7% (587 -> 628 tok/s).

### Speculation (P3)
- Acceptance does not fall with concurrency: about 2.9 tokens a window at 1 and 4 streams; 0.59-0.71 kept per offered draft by kind (coding highest, tool loop lowest); the drafter's stated chance is well calibrated (0.9+ kept 95%). Prompt lookup (`--suffix-draft 3`) is already on.
- 0039: `--draft-log` also traces batch windows (`FILE.batch`, content-free).
- **0041 `BASALT_BATCH_SPEC_MIN/MAX`**: batch windows were capped at T=5 (`kSpecMax=4`, forced minimum 2). 1/7: tokens/window 2.98 -> 3.18, tokens per verified row 0.795 -> 0.825, aggregate +0.5-1.5%, outputs identical. Adopted.

### Fresh baseline (doc 02/03, before 0037/0041)
| cell (16Ki, greedy) | agg tok/s | per-stream tok/s | mean GPU W |
|---|---|---|---|
| 1x coding / struct | 256 / 305 | 414 / 371 | 379 / 215 |
| 4x coding / struct | 371 / 569 | 155 / 174 | 441 / 325 |
Current build, same fixtures (fixed run ids): 1x coding 316, 1x struct 328, 4x coding about 505, 4x struct about 635 tok/s.

## 3. Tested and rejected (do not repeat without a new hypothesis)
| Item | Result |
|---|---|
| Static shallower draft depth (`--spec 4/3`) | default best or equal |
| Decode glue fusion, patches-fuse bits 1, 2 (as 0033/0034) | bit-exact on GPU (192/192 parity, 30/30 replies), no gain, bits 1+2 slightly worse. Bit 4 not applicable to NVFP4 KV |
| 0035 grid-stride expert items | no change |
| 0036 L2 bulk prefetch of expert rows | -4% expert time alone, worse together with U=3; off |
| 0038 U=6 for the 8-entry gate/up | one CTA an SM cancels it |
| 0040 MXFP8 wide stages | exact, -4% on MXFP8 layers, under 0.5% overall; off |
| `--draft-experts` | not an Inkling flag (DSpark is 3 dense layers) |

## 4. Findings to keep in mind
- **Greedy output depends slightly on batch composition.** One 4-stream structured near tie (`"FILE"` vs `"file"`) flips with which rows share a window, even with unchanged kernels (seen under `--spec 4` and once with U=3). Each expert entry is bit-identical across tile shapes; other row-dependent paths are the likely source. A finding, not a rollback trigger.
- The load tool's `server_timings.draft_n` covers only part of a reply; use the engine's done lines or the draft trace.
- The `kivi5 rollback` check in `inkling2_kv_nvfp4_parity` flaked once (format not used in production).
- `serve/config.py engine_flags_of` scans the engine binary for flag strings; a wrapper engine (profilers) must carry them (`tools/ratfire-prof-up.sh`).

## 5. Incidents this phase
About 75 minutes of total downtime, all self-inflicted during experiments, no data loss: start-limit hit by test restarts (5 min), two refused-flag starts with a 300 s wait each (10 min; `ratfire-set.sh` now fails fast), `pkill` patterns that matched their own ssh command (twice), profiled and A/B servers (about 55 min in total). The A/B `restore` once pointed at an older build for a few minutes (fixed). `ratfire-set.sh` calls `reset-failed`; it must not be reused in an automatic recovery loop.

## 6. Not done (from the Phase III brief)
- **Persistence:** NixOS module options for the RATFIRE env and build; repoint the host flake input to a reviewed, pushed revision.
- P0 items the user deferred ("focus on the model runner"): crash-recovery watchdog and OmniRoute degraded flag; paid-fallback audit of `hybrid/*` and `pool/tier1/*`; port 8010 consumers (nginx `vllm-api` 127.0.0.1:2701 used by an unidentified local client, 44 refusals in 6 h; nginx `vllm-metrics` :9091 scraped by 10.1.1.13, so Inkling has no Prometheus metrics); combined-build parity campaign beyond what each patch ran.
- Prefix-reuse measurement on real Menagerie traffic since 0030-0032 (no production traffic arrived during the session); Menagerie prompt-divergence work (P2).
- Adaptive prefill quantum (P6), attention at depth (P5 attention), MoE overlap characterization beyond 4 streams.
- Drafter improvement beyond scheduling: DSpark fine-tuning on target outputs, or tree verification. Both need a decision (hours of GPU time under the residential policy).
- Publication review and push (106 local commits); formal three-seed qualification (still not run, not claimed).

## 7. Tools added
`tools/ratfire-set.sh` (production drop-in setter, `EXTRA`, `EXTRA_ENV`), `ratfire-ckpt-run.sh` + `ratfire-ckpt-parity.py` (cached vs cold), `ratfire-prof-up.sh` / `-down.sh` / `ratfire-ncu-up.sh` (profiled server), `ratfire-prof-ab.sh` + `ratfire-xt-ab.sh` (controlled A/B: fresh server, warm-up, captured identical cell; `restore` returns to the adopted production settings), `ratfire-prof-timeline.py`, `ratfire-fuse-parity.sh`, `ratfire-xt-pattern/bench.cu`.
