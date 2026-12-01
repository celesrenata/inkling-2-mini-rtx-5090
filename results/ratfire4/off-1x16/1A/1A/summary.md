# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 5.19 s, aggregate completion 347.12 tok/s, tokens prompt 59052 cached 43008 completion 1801

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 0.293 | 0.101 | 0.768 | 0.860 | 0.883 |
| queue_s | 4 | 0.035 | 0.029 | 0.063 | 0.065 | 0.066 |
| itl_ms | 1773 | 2.259 | 0.026 | 8.233 | 13.735 | 34.099 |
| tpot_ms | 4 | 2.265 | 2.379 | 2.540 | 2.544 | 2.545 |
| completion_s | 4 | 1.297 | 1.295 | 1.578 | 1.605 | 1.612 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 4/4 | 1801 | 347.12 | 447.39 | 0.101 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
