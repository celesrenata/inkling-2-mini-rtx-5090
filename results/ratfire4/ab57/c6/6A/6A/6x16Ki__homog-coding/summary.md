# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 25.99 s, aggregate completion 923.31 tok/s, tokens prompt 171928 cached 73728 completion 24001

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.494 | 2.528 | 4.749 | 4.751 | 4.751 |
| queue_s | 12 | 0.016 | 0.018 | 0.020 | 0.021 | 0.021 |
| itl_ms | 23890 | 4.989 | 0.008 | 20.005 | 21.887 | 142.009 |
| tpot_ms | 12 | 4.975 | 4.981 | 5.541 | 5.661 | 5.691 |
| completion_s | 12 | 12.430 | 12.195 | 15.559 | 15.771 | 15.825 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 0.964

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 157.57 | 194.61 | 2.477 |
| 1 | coding | 2/2 | 3980 | 153.11 | 199.88 | 2.491 |
| 2 | coding | 2/2 | 3860 | 148.49 | 200.73 | 2.475 |
| 3 | coding | 2/2 | 3942 | 151.65 | 199.88 | 2.459 |
| 4 | coding | 2/2 | 4096 | 157.57 | 209.13 | 2.535 |
| 5 | coding | 2/2 | 4027 | 154.92 | 203.41 | 2.525 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
