# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 25.56 s, aggregate completion 930.90 tok/s, tokens prompt 172072 cached 75776 completion 23793

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.481 | 2.489 | 4.781 | 4.789 | 4.791 |
| queue_s | 12 | 0.018 | 0.018 | 0.025 | 0.026 | 0.026 |
| itl_ms | 23687 | 5.053 | 0.015 | 20.087 | 22.120 | 142.831 |
| tpot_ms | 12 | 5.080 | 5.011 | 6.089 | 6.593 | 6.719 |
| completion_s | 12 | 12.457 | 12.327 | 16.020 | 16.166 | 16.202 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.994, prefill tok/s 0.972

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4073 | 159.36 | 206.73 | 2.481 |
| 1 | coding | 2/2 | 4096 | 160.26 | 198.70 | 2.476 |
| 2 | coding | 2/2 | 3415 | 133.61 | 165.77 | 2.464 |
| 3 | coding | 2/2 | 4017 | 157.17 | 203.47 | 2.495 |
| 4 | coding | 2/2 | 4096 | 160.26 | 206.47 | 2.478 |
| 5 | coding | 2/2 | 4096 | 160.26 | 212.57 | 2.495 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
