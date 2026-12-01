# cell 5x96Ki  mix=homog:coding  (5 agents x 98304 ctx = 491520 positions)
requests 15: ok 15, errors 0 {}, cancelled 0 {}
wall 61.63 s, aggregate completion 51.45 tok/s, tokens prompt 1327725 cached 704562 completion 3171

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 15 | 15.984 | 13.867 | 35.537 | 35.539 | 35.539 |
| queue_s | 15 | 2.200 | 0.058 | 6.532 | 6.532 | 6.532 |
| itl_ms | 3067 | 19.535 | 0.020 | 21.886 | 120.705 | 7912.190 |
| tpot_ms | 15 | 20.355 | 14.114 | 56.803 | 85.733 | 92.966 |
| completion_s | 15 | 20.045 | 16.338 | 38.415 | 38.483 | 38.500 |

fairness (Jain): tok/s over wall 0.985, decode tok/s 0.880, prefill tok/s 0.621

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 676 | 10.97 | 30.44 | 0.923 |
| 1 | coding | 3/3 | 680 | 11.03 | 93.87 | 14.004 |
| 2 | coding | 3/3 | 668 | 10.84 | 43.80 | 6.278 |
| 3 | coding | 3/3 | 480 | 7.79 | 79.42 | 14.098 |
| 4 | coding | 3/3 | 667 | 10.82 | 63.81 | 13.867 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
