# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.30 s, aggregate completion 310.73 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.077 | 0.075 | 0.083 | 0.084 | 0.084 |
| queue_s | 3 | 0.019 | 0.020 | 0.021 | 0.021 | 0.021 |
| itl_ms | 380 | 2.807 | 0.058 | 8.707 | 17.196 | 26.064 |
| tpot_ms | 3 | 2.658 | 2.618 | 2.789 | 2.805 | 2.809 |
| completion_s | 3 | 0.433 | 0.431 | 0.463 | 0.466 | 0.466 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 310.73 | 375.89 | 0.075 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 210.785, "power_w_max": 346.33, "memory_used_mib_max": 20684.0, "util_pct_mean": 2.5, "energy_j_sampled": 279.50091000000003}}, "energy_j_sampled_total": 279.50091000000003, "j_per_completion_token": 0.6918339356435644, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
