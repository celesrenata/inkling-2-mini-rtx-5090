# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.39 s, aggregate completion 676.86 tok/s, tokens prompt 3866 cached 426 completion 1617

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.182 | 0.189 | 0.241 | 0.241 | 0.241 |
| queue_s | 12 | 0.022 | 0.021 | 0.027 | 0.028 | 0.028 |
| itl_ms | 1509 | 4.645 | 1.096 | 12.593 | 50.871 | 159.790 |
| tpot_ms | 12 | 4.392 | 4.312 | 5.499 | 5.519 | 5.524 |
| completion_s | 12 | 0.770 | 0.758 | 0.956 | 0.976 | 0.980 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.982

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 169.11 | 216.27 | 0.186 |
| 1 | struct | 3/3 | 415 | 173.72 | 228.89 | 0.193 |
| 2 | struct | 3/3 | 402 | 168.27 | 225.50 | 0.195 |
| 3 | struct | 3/3 | 396 | 165.76 | 240.17 | 0.185 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
