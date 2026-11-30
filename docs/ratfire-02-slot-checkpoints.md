# RATFIRE 02: batch slots lost their checkpoints (patch 0032), fresh concurrency baseline

Date: 2026-11-29 22:00-22:40 PST. Host esnixi, RTX 5090. GPU time for this section: about 12 minutes of short load cells (4 to 16 agent-turns each, about 1 minute per cell), 6 service restarts.

## Fresh baseline (exact production configuration plus 0030/0031, stride 2048, msg 2)
`tools/inkling2-load`, closed loop, greedy, 3 turns per agent, 16Ki budget. Results: `results/ratfire-baseline/20261129-220115/`.

| Cell | agg tok/s | TTFT p50 / p95 s | per-stream tok/s (1/TPOT p50) | mean GPU W |
|---|---|---|---|---|
| 1x coding | 256 | 0.72 / 0.76 | 414 | 379 |
| 2x coding | 267 | 0.77 / 1.45 | 254 | 370 |
| 3x coding | 318 | 1.41 / 2.16 | 251 | 433 |
| 4x coding | 371 | 1.12 / 2.84 | 155 | 441 |
| 1x struct | 305 | 0.08 / 0.09 | 371 | 215 |
| 2x struct | 429 | 0.10 / 0.16 | 258 | 260 |
| 3x struct | 502 | 0.15 / 0.22 | 222 | 315 |
| 4x struct | 569 | 0.12 / 0.28 | 174 | 325 |

Coding agg tok/s includes the prompt read time in the denominator. In that run the coding cells reused almost nothing (39,672 prompt tokens, 46 cached at 1x), which led to the finding below.

## Finding: a batch slot keeps two checkpoints
At admission, `select_slot_checkpoints` (`src/program/serve/prompt_parts.hpp`) moves only the conversation's shortest (root) and longest checkpoint into the slot. `slot_turn_checkpoint` (`runtime.cpp`) then replaces the longest with each new turn checkpoint. Every stride and message checkpoint of a slot 1-3 conversation is lost. Engine log: 14 checkpoints after the first read, then 9, 2, 1, and the next turn resumed at 23 tokens with `live_lcp=13201`. Slot 0 keeps the main chain, which is why the single-client parity tests in 01 passed and did not show this.

## Patch 0032: `BASALT_CKPT_SLOT_ALL=1`
The slot takes every checkpoint on its conversation's path. A new turn checkpoint evicts the least recently used non-root one past `--prompt-cache`. The shared pool (`trim_check_pool`, 56 x 112.9 MiB) still bounds the total. Off when unset. Build `/nix/store/qfx3fm39kv04b3a0nw01mzdr9az0akap-basalt-inkling2-ratfire-0.5.7` (flake attr `basalt-ratfire` = candidate + 0030 + 0031 + 0032).

## Exactness and effect (4x16Ki coding, 3 turns, fixed `--run-id rfexact`, greedy; `results/ratfire-exactid-{0,1}`)
- All 12 replies identical between SLOT_ALL=1 and SLOT_ALL=0, with 4 concurrent slots.
- Cached tokens on turns 2-3 for agents 1-3: 12,288 with SLOT_ALL=1 vs 23-25 without. Agent 0 (slot 0) reused 12,288 both ways.
- Aggregate 534 vs 397 tok/s (+35%); TTFT p50 0.21 vs 0.80 s.
- Earlier canary runs (`results/ratfire-slotall-{0,1}`): no foreign secrets in either run (no cross-session contamination). Reuse 77.5% vs 23.4% at 4x, 62.1% vs 31.1% at 2x. The canary misses were length cut-offs, at the same rate in both runs.

## Production now
Runtime drop-in `/run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf`: the build above, `BASALT_CKPT_STRIDE=2048 BASALT_CKPT_MSG=2 BASALT_CKPT_MSG_IDS=200000,200001,200002,200003 BASALT_CKPT_SLOT_ALL=1 --prompt-cache 24 --checkpoint-pool-mib 8192`. Set by `tools/ratfire-set.sh`. A reboot restores the frozen configuration. Rollback: delete the drop-in, `systemctl daemon-reload`, restart.

## Notes
- `tools/ratfire-set.sh` calls `systemctl reset-failed` before each restart so test cycles do not hit `StartLimitBurst`. Do not reuse it in an automatic recovery loop.
- The coding fixture puts repository and task in one user message, so the stride (12,288 of about 13,190) is the only usable boundary. Real Menagerie turns have message boundaries for 0031 to use.
- Still to do: make the settings persistent in the NixOS module; read the prefix-reuse ledger on real Menagerie work; profile decode at 1-4 streams (per-stream tok/s falls from 414 to 155 between 1x and 4x coding).
