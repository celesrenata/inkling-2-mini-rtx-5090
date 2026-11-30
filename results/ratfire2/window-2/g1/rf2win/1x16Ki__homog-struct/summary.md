# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.38 s, aggregate completion 289.69 tok/s, tokens prompt 971 cached 111 completion 400

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.088 | 0.086 | 0.092 | 0.092 | 0.093 |
| queue_s | 3 | 0.020 | 0.020 | 0.021 | 0.021 | 0.021 |
| itl_ms | 370 | 2.989 | 0.069 | 10.008 | 18.967 | 26.835 |
| tpot_ms | 3 | 2.813 | 2.889 | 2.973 | 2.980 | 2.982 |
| completion_s | 3 | 0.460 | 0.444 | 0.499 | 0.504 | 0.506 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 400 | 289.69 | 356.07 | 0.086 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 246.73499999999999, "power_w_max": 416.26, "memory_used_mib_max": 14830.0, "util_pct_mean": 9.0, "energy_j_sampled": 346.90941000000004}}, "energy_j_sampled_total": 346.90941000000004, "j_per_completion_token": 0.8672735250000001, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
