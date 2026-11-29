# inkling2-load

Concurrency load generator for the Inkling 2 Mini deployment. Python 3, standard library only, runs on the Mac and talks to any OpenAI-style streaming endpoint. Design, run plans and the Basalt capability survey: `docs/ws-b-concurrency.md`.

```
./inkling2-load matrix                 # the agents x context matrix and the workload kinds
./inkling2-load selftest               # unit checks + end-to-end runs against the built-in stub (no GPU, no network)
./inkling2-load stub --port 18998      # serve the stub, to try `run` by hand
./inkling2-load run --endpoint http://HOST:PORT --model NAME --cells 8x32Ki 16x32Ki --mix homog:coding hetero \
    --turns 4 --calibrate --canary --return-progress --gpu ssh:USER@HOST --out results-load
```

## What a run does
Each cell starts N agent threads (closed loop: one request at a time per agent, `--turns` requests or `--duration` seconds, optional `--think-ms`, `--stagger-ms`). Agent i sends the header `x-session-id: <run>-agent-i` (`--session-header ''` to send none), which Basalt uses for slot affinity. Requests are `stream: true` with `stream_options.include_usage`, temperature 0 unless changed.

Cells: `1x256Ki 2x128Ki 4x64Ki 8x32Ki 8x64Ki 16x32Ki 32x16Ki` (default set), `8x128Ki` with `--include-conditional`, or any `AxC` such as `3x4Ki`. `Ki` = 1024 tokens. The context is each agent's budget: prompt target plus `max_tokens` stays inside it. `inkling2-load run --dry-run` prints the plan and the total positions per cell, to compare with the engine's `KV pool` line.

Mixes (`--mix`, several allowed, each is its own cell run): `homog:struct|coding|reasoning|toolloop`, `hetero` (struct 40%, coding 30%, reasoning 20%, toolloop 10%; every kind present from 4 agents), `kind:weight,...`.

| Kind | Prompt | Turns |
|---|---|---|
| struct | short structured extraction, about 2% of the context, capped at 3000 tokens, 192 new tokens | new record each turn |
| coding | pseudo-repository, 60% of the context, 512 new tokens | same repository, new task each turn (prefix reuse) |
| reasoning | prose with 24 numbered facts through 60% of the context, 1024 new tokens | same text, new question each turn |
| toolloop | starts small; each turn appends the previous reply and a synthetic tool result until 80% of the context, then restarts | grows |

Override with `--fill`, `--fill-scale`, `--max-tokens`, `--shared-prefix-chars` (a prefix common to all agents, for prefix-cache sharing), `--cancel-frac` with `--cancel-phase prefill|decode|mixed` (`--cancel-prefill-ms`, `--cancel-decode-chunks`), `--canary` (per-agent secret, reply must end with `CODE: <own secret>`; any other agent's secret in a reply is flagged), `--keep-text`, `--extra-body JSON`.

Prompt sizes are character estimates (`--chars-per-token`, default 4.0). `--calibrate` sends two `max_tokens=1` probes and measures it from `usage.prompt_tokens`. Every record keeps the estimated and the actual prompt tokens.

## Artifacts (`--out/<run>/<cell>__<mix>/`)
- `requests.jsonl`: one raw record per request (written as it finishes). Fields: `agent kind turn epoch t_submit_s t_end_s ok error http_status finish_reason cancelled cancel_phase cancel_requested queue_s queue_source first_event_s first_progress_s ttft_s completion_s itl_ms[] tpot_ms chunks keepalives prompt_tokens completion_tokens cached_tokens est_prompt_tokens usage server_timings chunk_ts_ms[]` (and `text`, `canary_ok`, `foreign_secrets` when those options are on).
- `metrics.jsonl` and `metrics-series.json`: `GET /metrics` every `--metrics-interval` s (series starting `basalt_`, `vllm:`, `llamacpp:`), first/last/max/delta per series. `--no-metrics` turns it off; an unreachable `/metrics` is noted in the summary.
- `gpu.jsonl`: `nvidia-smi --query-gpu` samples (power, memory used/total, utilization, temperature, SM clock) every `--gpu-interval` s, local or `--gpu ssh:USER@HOST`; `--gpu off` disables it. When `nvidia-smi` is missing the summary says so and `gpu` is null.
- `summary.json`, `summary.md`: the cell summary; the run directory also has `run.json` (argv, endpoint, git rev, calibration), `index.json` and a concatenated `summary.md`.

## Metric definitions
- `ttft_s`: submit to the first chunk carrying text, reasoning or a tool call.
- `queue_s`: submit to the first `prompt_progress` chunk when `--return-progress` is on and the server sends one, else submit to the first SSE event (`queue_source` says which). Basalt's OpenAI stream sends a role chunk before a request has a slot, so without `--return-progress` `queue_s` is near zero even when the request waits; the summary adds a note then. That `prompt_progress` appears only after admission is unverified.
- `itl_ms`: gaps between consecutive chunks that carry text. A chunk can hold several tokens (speculative acceptance), so this is per chunk. `tpot_ms` = (completion - ttft) / (completion_tokens - 1), the per-token figure.
- `completion_s`: submit to `[DONE]`. Cancelled and failed requests are excluded from the latency percentiles and counted separately.
- Percentiles: linear interpolation over the requests (ITL: over all gaps of all requests).
- Jain index `(sum x)^2 / (n sum x^2)`: `jain_tok_s_over_wall` over per-agent completion tokens per wall second; `jain_decode_tok_s` over per-agent decode tokens per second of decode time; `jain_prefill_tok_s` over prompt tokens per TTFT second. In a heterogeneous mix the first one mostly measures workload size; read the other two.
- Aggregate throughput: completion tokens of successful requests over the wall time from the first submit to the last end of the cell.
- Energy: trapezoid integral of the sampled power, an estimate bounded by the sampling interval; J per completion token divides it by the cell's completion tokens.

## Selftest
`./inkling2-load selftest` runs the checks listed in `docs/ws-b-concurrency.md` section 4 against `il/stub.py` in about 5 s. The stub's timings are its own parameters; a number it produces is never evidence about a real server.
