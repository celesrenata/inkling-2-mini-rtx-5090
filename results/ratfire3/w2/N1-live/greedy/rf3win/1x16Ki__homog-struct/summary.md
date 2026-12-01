# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.30 s, aggregate completion 341.00 tok/s, tokens prompt 1059 cached 135 completion 444

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.070 | 0.069 | 0.074 | 0.074 | 0.075 |
| queue_s | 3 | 0.017 | 0.016 | 0.020 | 0.021 | 0.021 |
| itl_ms | 414 | 2.602 | 0.077 | 8.031 | 13.129 | 23.700 |
| tpot_ms | 3 | 2.474 | 2.451 | 2.625 | 2.641 | 2.645 |
| completion_s | 3 | 0.434 | 0.429 | 0.467 | 0.470 | 0.471 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 444 | 341.00 | 404.40 | 0.069 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 239.32999999999998, "power_w_max": 371.75, "memory_used_mib_max": 19254.0, "util_pct_mean": 60.5, "energy_j_sampled": 316.39426}}, "energy_j_sampled_total": 316.39426, "j_per_completion_token": 0.7125996846846846, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
