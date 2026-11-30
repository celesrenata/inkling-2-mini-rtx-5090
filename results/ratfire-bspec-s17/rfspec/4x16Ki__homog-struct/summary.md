# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.53 s, aggregate completion 634.49 tok/s, tokens prompt 5170 cached 429 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.190 | 0.184 | 0.270 | 0.270 | 0.270 |
| queue_s | 12 | 0.020 | 0.019 | 0.025 | 0.027 | 0.027 |
| itl_ms | 1503 | 5.093 | 3.975 | 12.923 | 58.527 | 116.757 |
| tpot_ms | 12 | 4.829 | 4.981 | 5.701 | 5.711 | 5.713 |
| completion_s | 12 | 0.834 | 0.832 | 0.973 | 1.046 | 1.064 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.991

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 159.41 | 212.44 | 0.229 |
| 1 | struct | 3/3 | 395 | 155.86 | 206.11 | 0.205 |
| 2 | struct | 3/3 | 407 | 160.60 | 211.21 | 0.162 |
| 3 | struct | 3/3 | 402 | 158.62 | 197.53 | 0.122 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
