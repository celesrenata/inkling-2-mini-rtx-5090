# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 27.00 s, aggregate completion 904.28 tok/s, tokens prompt 171872 cached 73728 completion 24416

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.459 | 2.491 | 4.690 | 4.697 | 4.698 |
| queue_s | 12 | 0.017 | 0.017 | 0.023 | 0.024 | 0.024 |
| itl_ms | 24300 | 5.075 | 0.017 | 19.724 | 21.351 | 252.262 |
| tpot_ms | 12 | 5.058 | 5.055 | 5.526 | 5.712 | 5.759 |
| completion_s | 12 | 12.738 | 12.689 | 15.512 | 15.597 | 15.618 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.968

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 151.70 | 196.98 | 2.436 |
| 1 | coding | 2/2 | 4096 | 151.70 | 210.62 | 2.435 |
| 2 | coding | 2/2 | 4094 | 151.63 | 200.59 | 2.492 |
| 3 | coding | 2/2 | 4096 | 151.70 | 197.29 | 2.440 |
| 4 | coding | 2/2 | 3987 | 147.66 | 180.47 | 2.457 |
| 5 | coding | 2/2 | 4047 | 149.89 | 203.27 | 2.491 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
