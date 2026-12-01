# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 25.48 s, aggregate completion 962.45 tok/s, tokens prompt 171872 cached 73728 completion 24525

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.428 | 2.473 | 4.654 | 4.660 | 4.662 |
| queue_s | 12 | 0.016 | 0.016 | 0.022 | 0.023 | 0.023 |
| itl_ms | 24418 | 4.980 | 0.017 | 19.456 | 20.898 | 138.559 |
| tpot_ms | 12 | 4.962 | 4.969 | 5.270 | 5.309 | 5.319 |
| completion_s | 12 | 12.564 | 12.451 | 15.442 | 15.527 | 15.549 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 0.977

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 160.74 | 198.34 | 2.419 |
| 1 | coding | 2/2 | 4096 | 160.74 | 210.44 | 2.418 |
| 2 | coding | 2/2 | 4094 | 160.66 | 199.85 | 2.408 |
| 3 | coding | 2/2 | 4096 | 160.74 | 198.45 | 2.419 |
| 4 | coding | 2/2 | 4096 | 160.74 | 199.21 | 2.432 |
| 5 | coding | 2/2 | 4047 | 158.82 | 203.50 | 2.474 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
