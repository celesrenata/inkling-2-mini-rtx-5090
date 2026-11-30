# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.58 s, aggregate completion 622.16 tok/s, tokens prompt 5170 cached 429 completion 1605

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.182 | 0.163 | 0.269 | 0.269 | 0.269 |
| queue_s | 12 | 0.022 | 0.021 | 0.027 | 0.027 | 0.027 |
| itl_ms | 1500 | 5.193 | 3.839 | 14.092 | 60.004 | 129.107 |
| tpot_ms | 12 | 4.924 | 4.850 | 5.805 | 6.089 | 6.160 |
| completion_s | 12 | 0.836 | 0.815 | 1.003 | 1.106 | 1.131 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.972

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 156.61 | 208.50 | 0.165 |
| 1 | struct | 3/3 | 394 | 152.73 | 207.54 | 0.182 |
| 2 | struct | 3/3 | 405 | 156.99 | 190.97 | 0.107 |
| 3 | struct | 3/3 | 402 | 155.83 | 205.21 | 0.123 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
