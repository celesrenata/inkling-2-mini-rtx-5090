# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.85 s, aggregate completion 315.69 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.318 | 0.210 | 0.566 | 0.597 | 0.605 |
| queue_s | 3 | 0.043 | 0.027 | 0.070 | 0.074 | 0.075 |
| itl_ms | 1512 | 2.570 | 0.042 | 11.540 | 21.729 | 50.708 |
| tpot_ms | 3 | 2.551 | 2.747 | 2.955 | 2.973 | 2.978 |
| completion_s | 3 | 1.617 | 1.720 | 1.980 | 2.003 | 2.009 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 315.69 | 392.23 | 0.210 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 412.395, "power_w_max": 447.32, "memory_used_mib_max": 19478.0, "util_pct_mean": 67.25, "energy_j_sampled": 2090.859345}}, "energy_j_sampled_total": 2090.859345, "j_per_completion_token": 1.3647906951697126, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
