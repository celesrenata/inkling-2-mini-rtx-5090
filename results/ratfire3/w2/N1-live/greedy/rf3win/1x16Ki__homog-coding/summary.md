# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.06 s, aggregate completion 377.73 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.293 | 0.132 | 0.569 | 0.607 | 0.617 |
| queue_s | 3 | 0.037 | 0.026 | 0.061 | 0.064 | 0.065 |
| itl_ms | 1512 | 2.093 | 0.052 | 7.706 | 14.098 | 26.234 |
| tpot_ms | 3 | 2.076 | 2.192 | 2.231 | 2.234 | 2.235 |
| completion_s | 3 | 1.351 | 1.243 | 1.708 | 1.749 | 1.759 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 377.73 | 481.83 | 0.132 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 310.57, "power_w_max": 410.78, "memory_used_mib_max": 19332.0, "util_pct_mean": 69.66666666666667, "energy_j_sampled": 1350.3037900000002}}, "energy_j_sampled_total": 1350.3037900000002, "j_per_completion_token": 0.8813993407310706, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
