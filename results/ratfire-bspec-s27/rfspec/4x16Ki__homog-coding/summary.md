# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.53 s, aggregate completion 499.35 tok/s, tokens prompt 158415 cached 98304 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.121 | 0.192 | 2.998 | 2.998 | 2.999 |
| queue_s | 12 | 0.054 | 0.061 | 0.073 | 0.074 | 0.074 |
| itl_ms | 5176 | 4.730 | 3.029 | 14.261 | 20.360 | 144.220 |
| tpot_ms | 12 | 4.702 | 4.882 | 5.806 | 5.993 | 6.040 |
| completion_s | 12 | 3.169 | 2.903 | 5.491 | 5.503 | 5.506 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 145.90 | 214.22 | 0.190 |
| 1 | coding | 3/3 | 1317 | 125.10 | 202.39 | 0.271 |
| 2 | coding | 3/3 | 1315 | 124.91 | 217.67 | 0.193 |
| 3 | coding | 3/3 | 1089 | 103.44 | 221.71 | 0.173 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
