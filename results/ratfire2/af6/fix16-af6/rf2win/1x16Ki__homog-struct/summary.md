# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.18 s, aggregate completion 341.95 tok/s, tokens prompt 971 cached 111 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.069 | 0.070 | 0.072 | 0.072 | 0.072 |
| queue_s | 3 | 0.017 | 0.016 | 0.020 | 0.021 | 0.021 |
| itl_ms | 380 | 2.543 | 0.048 | 8.163 | 14.149 | 21.918 |
| tpot_ms | 3 | 2.431 | 2.467 | 2.675 | 2.694 | 2.698 |
| completion_s | 3 | 0.394 | 0.406 | 0.414 | 0.415 | 0.415 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 341.95 | 412.26 | 0.070 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
