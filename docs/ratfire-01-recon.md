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
