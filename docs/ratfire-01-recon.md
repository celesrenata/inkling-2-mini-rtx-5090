# Operation RATFIRE, recon 01 (read-only, no GPU time used)

Date: 2026-11-29 night. Host: esnixi (192.168.133.3). All checks were read-only (ssh, journal, engine log, source reading). No service was touched.

## Production state verified
- `inkling2-rtx.service` active since 21:08:26 PST, NRestarts=0. `qwen27b.service` inactive. GPU idle: 34 W, 48 C, 20.7 GiB used.
- Engine command line: `--kv nvfp4 --parallel 4 --max-context 163840`, env `BASALT_NVFP4_READER=d1`, `BASALT_NVFP4_WRITER=f6`, `BASALT_PROMPT_ATTN=fp8`, `BASALT_PROMPT_QUANTUM=4096`. Matches the frozen configuration. Binary `basalt-inkling2-candidate-0.5.7`.
- Restart policy: `Restart=on-failure`, `RestartSec=10`, `StartLimitBurst=5` per 600 s. This is a bounded loop already, but nothing tells OmniRoute the engine is degraded and nothing classifies interrupted requests.
- `/metrics` on 18081 returns JSON (engine, live, request ring), not Prometheus text. No Prometheus endpoint found at `/metrics/prometheus` or `/prometheus`.

## Port 8010 consumers (Qwen frontend, now down)
1. nginx `vllm-api` listens on 127.0.0.1:2701 and proxies to 127.0.0.1:8010. 44 refused `POST /v1/chat/completions` in the last 6 h, all from 127.0.0.1 (a local client of port 2701; not yet identified).
2. nginx `vllm-metrics` listens on 0.0.0.0:9091 and proxies to 127.0.0.1:8010/metrics. A scraper at 10.1.1.13 polled it 1,911 times in 6 h and gets connection refused. Inkling GPU metrics are therefore not in that Prometheus.
Neither should be pointed at Inkling without accurate model metadata. Action: identify the 2701 client, then repoint it to OmniRoute; decide on an Inkling metrics exporter for 10.1.1.13.

## Checkpoint gap: mechanism (source: pinned Basalt 6035661e + patches 0001-0006, 0010-0029, 0201)
- A checkpoint is the "running state": the sliding-window rings of every windowed visit plus the convolution rings (`running_state` in `src/models/inkling2/session.cpp`). Full-attention KV is not copied; it lives in the slot's KV pool by position. A save is only legal within `kWindowRows` positions of the ring head, so checkpoints can only be taken at read boundaries during prefill.
- Size: 112.9 MiB per checkpoint. Pool: 20 checkpoints (2,371 MiB page-locked). Host RAM: 125 GB total, about 105 GB available.
- Placement (`src/program/serve/request_prefill.cpp`): the read stops at `root_at` (end of system prompt), `media_at`, `turn_at` (last turn token, or last token for this model) and `n-1`. Defaults: `--prompt-cache 6` per chain, `--prompt-cache-every 16384`.
- Live evidence, engine log 20:50:37: prompt 19,511 tokens, live conversation in the own slot matched 18,996 tokens, but only checkpoints at 14,292 (root) and the end of the previous prompt (19,510) existed. The one past the divergence is unusable, so the engine resumed at 14,292 and re-read 4,704 tokens that were already in the slot's KV. The slot's live state cannot be rewound because the rings have moved on.
- Consequence: the loss is bounded by the distance from the divergence to the nearest earlier checkpoint. A checkpoint every 2,048 tokens caps that at under 2,048 tokens. A checkpoint at the start of the last message(s) before `n-1` would catch Menagerie's typical rewrite of the final turn.

## First candidate experiment (not applied; needs a service restart, so needs authorization)
Config only, no code: `--prompt-cache-every 2048` (or 4096, aligned with the prompt quantum), `--prompt-cache 24`, `--checkpoint-pool-mib` about 8192 (about 72 checkpoints, 8 GB pinned of about 105 GB free). Cost per save: 113 MiB device-to-host, a few ms at PCIe 5 rates, small against reading 2,048 tokens. Expected effect from the 20:50 example: re-read drops from 4,704 to at most 2,048 tokens. Must be checked with the existing exactness test (cached vs cold) before use.
A code change (checkpoint at the previous message boundary before `n-1`, selectable by flag) would remove most of the rest and should follow.

## Open items
- Combined-build GPU parity run: not done (needs a GPU window).
- Crash recovery watchdog, OmniRoute degraded flag, paid-fallback audit of `hybrid/*` and `pool/tier1/*`: not started.
- Publication review: not started.

## Result 01: stride checkpoints (patch 0030), deployed 21:48 PST
- Correction: `--prompt-cache-every` is parsed only by the qwen4exp model; the Inkling engine rejects it (status 2, one failed start at 21:3x). Patch 0030 adds the equivalent for Inkling: `BASALT_CKPT_STRIDE=N` stops the prompt read at every absolute multiple of N and keeps a periodic (source 1) checkpoint there. Absolute multiples, so the next prompt of the same chain finds them. Off when unset.
- Build: flake attr `basalt-ratfire` (candidate + 0030), `/nix/store/9k7j35bh38q9zqfi2v591l16v2888vmz-basalt-inkling2-ratfire-0.5.7`.
- Parity (`tools/ratfire-ckpt-run.sh`, `tools/ratfire-ckpt-parity.py`, greedy, 40,899-token prompt, fresh engine per phase): warm reply after restoring a stride checkpoint at 38,912 is token-identical to the cold reply (content and reasoning, 96 tokens).
- Effect on the divergent prompt: stride off resumed at 0 and read 40,899 tokens in 2,063 ms; stride 2048 resumed at 38,912 and read 1,987 tokens in 128 ms. Writing 20 stride checkpoints during the cold read cost 2,270 ms vs 2,063 ms, about 10% extra on a cold read (about 10 ms per checkpoint).
- Production now runs `basalt-ratfire` with `BASALT_CKPT_STRIDE=2048 --prompt-cache 24 --checkpoint-pool-mib 8192` (56 checkpoints, 6.4 GB pinned) through the runtime drop-in `/run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf`. It disappears at reboot, which restores the frozen configuration. Immediate rollback: `rm` that file, `systemctl daemon-reload`, `systemctl restart inkling2-rtx`.
- Incident: my test restarts hit `StartLimitBurst=5/600s`; Inkling was down for about 5 minutes (21:43-21:48) until `reset-failed`. The crash-recovery design needs to account for this limit.
- Not yet done: make it persistent in the NixOS module; measure reuse on real Menagerie traffic via the 0029 ledger.

## Result 02: message-boundary checkpoints (patch 0031), deployed 22:00 PST
- `BASALT_CKPT_MSG=K` with `BASALT_CKPT_MSG_IDS=200000,200001,200002,200003` (<|message_user|>, _model, _system, _tool, resolved through /tokenize): the read also checkpoints right before each of the last K message starts. Inkling's turn checkpoint sits at the last token, so before 0031 the start of the last message was never a checkpoint.
- Parity (MODE=msgs, greedy, 23,299-token agent-style prompt whose last user message differs only in an environment_details timestamp): warm reply identical to cold (96 tokens, content and reasoning). Resume at 21,322, the start of the last user message, 17 tokens before the divergence at 21,339; 1,977 tokens read in 147 ms. Without 0031 the nearest checkpoint was the stride point 20,480.
- Production: `/nix/store/dvqh5qk6h97wsv2lq9cyx1q8zmx36nzx-basalt-inkling2-ratfire-0.5.7`, BASALT_CKPT_STRIDE=2048, BASALT_CKPT_MSG=2, same runtime drop-in and rollback as result 01.
