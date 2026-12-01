# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 5.69 s, aggregate completion 350.37 tok/s, tokens prompt 59132 cached 43008 completion 1993

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 0.269 | 0.085 | 0.713 | 0.801 | 0.823 |
| queue_s | 4 | 0.016 | 0.016 | 0.018 | 0.018 | 0.018 |
| itl_ms | 1967 | 2.341 | 0.031 | 8.215 | 13.212 | 38.076 |
| tpot_ms | 4 | 2.316 | 2.299 | 2.408 | 2.418 | 2.421 |
| completion_s | 4 | 1.421 | 1.275 | 1.913 | 1.997 | 2.017 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 4/4 | 1993 | 350.37 | 431.50 | 0.085 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
