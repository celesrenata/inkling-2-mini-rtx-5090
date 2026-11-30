# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.59 s, aggregate completion 620.04 tok/s, tokens prompt 5170 cached 429 completion 1606

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.185 | 0.180 | 0.268 | 0.268 | 0.268 |
| queue_s | 12 | 0.023 | 0.022 | 0.029 | 0.030 | 0.030 |
| itl_ms | 1501 | 5.236 | 4.316 | 12.103 | 60.129 | 113.431 |
| tpot_ms | 12 | 4.979 | 4.905 | 5.885 | 6.004 | 6.034 |
| completion_s | 12 | 0.847 | 0.834 | 1.013 | 1.101 | 1.123 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.978

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 155.97 | 200.37 | 0.148 |
| 1 | struct | 3/3 | 393 | 151.73 | 209.09 | 0.216 |
| 2 | struct | 3/3 | 407 | 157.13 | 191.49 | 0.110 |
| 3 | struct | 3/3 | 402 | 155.20 | 202.62 | 0.206 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
