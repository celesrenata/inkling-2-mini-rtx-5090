# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 7.96 s, aggregate completion 355.69 tok/s, tokens prompt 79259 cached 0 completion 2833

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 4.659 | 4.661 | 4.664 | 4.664 | 4.664 |
| queue_s | 6 | 0.061 | 0.070 | 0.075 | 0.075 | 0.075 |
| itl_ms | 2791 | 6.023 | 4.373 | 17.898 | 23.292 | 130.432 |
| tpot_ms | 6 | 5.909 | 5.891 | 6.375 | 6.441 | 6.458 |
| completion_s | 6 | 7.463 | 7.664 | 7.919 | 7.953 | 7.962 |

fairness (Jain): tok/s over wall 0.966, decode tok/s 0.997, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 64.28 | 173.54 | 4.648 |
| 1 | coding | 1/1 | 273 | 34.28 | 184.73 | 4.664 |
| 2 | coding | 1/1 | 512 | 64.28 | 176.24 | 4.663 |
| 3 | coding | 1/1 | 512 | 64.28 | 163.22 | 4.660 |
| 4 | coding | 1/1 | 512 | 64.28 | 154.85 | 4.662 |
| 5 | coding | 1/1 | 512 | 64.28 | 166.15 | 4.661 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 467.48999999999995, "power_w_max": 560.13, "memory_used_mib_max": 21399.0, "util_pct_mean": 74.4, "energy_j_sampled": 3918.5896000000002}}, "energy_j_sampled_total": 3918.5896000000002, "j_per_completion_token": 1.3831943522767385, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 5, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
