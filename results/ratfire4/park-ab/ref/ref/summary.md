# cell 5x96Ki  mix=homog:coding  (5 agents x 98304 ctx = 491520 positions)
requests 15: ok 15, errors 0 {}, cancelled 0 {}
wall 223.66 s, aggregate completion 14.56 tok/s, tokens prompt 1326705 cached 176152 completion 3256

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 15 | 17.898 | 12.254 | 32.142 | 36.880 | 38.065 |
| queue_s | 15 | 2.174 | 0.019 | 6.497 | 6.500 | 6.501 |
| itl_ms | 3151 | 264.944 | 0.025 | 23.561 | 6877.067 | 25688.068 |
| tpot_ms | 15 | 263.775 | 250.459 | 447.935 | 483.760 | 492.716 |
| completion_s | 15 | 73.567 | 74.953 | 124.689 | 142.853 | 147.395 |

fairness (Jain): tok/s over wall 0.988, decode tok/s 0.991, prefill tok/s 0.258

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 768 | 3.43 | 4.52 | 17.721 |
| 1 | coding | 3/3 | 575 | 2.57 | 3.67 | 17.668 |
| 2 | coding | 3/3 | 580 | 2.59 | 3.43 | 11.812 |
| 3 | coding | 3/3 | 666 | 2.98 | 3.83 | 11.354 |
| 4 | coding | 3/3 | 667 | 2.98 | 3.94 | 12.254 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
