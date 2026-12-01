# cell 6x32Ki  mix=hetero  (6 agents x 32768 ctx = 196608 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 15.47 s, aggregate completion 542.30 tok/s, tokens prompt 163585 cached 71807 completion 8390

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.418 | 2.462 | 4.618 | 4.630 | 4.633 |
| queue_s | 12 | 0.016 | 0.015 | 0.024 | 0.025 | 0.025 |
| itl_ms | 8287 | 5.701 | 0.028 | 18.219 | 20.286 | 273.052 |
| tpot_ms | 12 | 5.999 | 6.492 | 7.739 | 8.052 | 8.131 |
| completion_s | 12 | 6.364 | 5.914 | 11.132 | 11.767 | 11.926 |

fairness (Jain): tok/s over wall 0.871, decode tok/s 0.965, prefill tok/s 0.529

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 2/2 | 1099 | 71.04 | 146.25 | 2.416 |
| 1 | coding | 2/2 | 1832 | 118.41 | 212.15 | 2.465 |
| 2 | reasoning | 2/2 | 523 | 33.80 | 145.78 | 2.376 |
| 3 | toolloop | 2/2 | 1814 | 117.25 | 171.92 | 2.463 |
| 4 | struct | 2/2 | 1074 | 69.42 | 137.28 | 2.414 |
| 5 | coding | 2/2 | 2048 | 132.37 | 219.89 | 2.377 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
