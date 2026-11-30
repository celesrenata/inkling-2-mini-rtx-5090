# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.51 s, aggregate completion 644.27 tok/s, tokens prompt 3866 cached 426 completion 1614

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.152 | 0.108 | 0.244 | 0.245 | 0.245 |
| queue_s | 12 | 0.021 | 0.021 | 0.024 | 0.024 | 0.025 |
| itl_ms | 1503 | 5.097 | 3.727 | 13.177 | 57.730 | 121.836 |
| tpot_ms | 12 | 4.839 | 4.864 | 5.847 | 6.166 | 6.246 |
| completion_s | 12 | 0.800 | 0.766 | 0.986 | 1.014 | 1.021 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 405 | 161.67 | 196.48 | 0.108 |
| 1 | struct | 3/3 | 411 | 164.06 | 200.41 | 0.109 |
| 2 | struct | 3/3 | 401 | 160.07 | 224.08 | 0.113 |
| 3 | struct | 3/3 | 397 | 158.47 | 205.77 | 0.103 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 309.4266666666667, "power_w_max": 427.87, "memory_used_mib_max": 19264.0, "util_pct_mean": 64.33333333333333, "energy_j_sampled": 691.6366499999999}}, "energy_j_sampled_total": 691.6366499999999, "j_per_completion_token": 0.42852332713754643, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
