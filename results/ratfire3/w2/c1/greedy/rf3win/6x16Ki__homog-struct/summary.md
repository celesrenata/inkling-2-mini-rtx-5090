# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.63 s, aggregate completion 743.10 tok/s, tokens prompt 6380 cached 813 completion 2697

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.249 | 0.257 | 0.372 | 0.372 | 0.372 |
| queue_s | 18 | 0.022 | 0.021 | 0.029 | 0.029 | 0.029 |
| itl_ms | 2526 | 6.293 | 4.026 | 16.162 | 63.619 | 262.028 |
| tpot_ms | 18 | 6.010 | 6.059 | 7.368 | 7.774 | 7.875 |
| completion_s | 18 | 1.144 | 1.126 | 1.375 | 1.469 | 1.493 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 0.942

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 443 | 122.06 | 161.41 | 0.257 |
| 1 | struct | 3/3 | 462 | 127.29 | 151.49 | 0.116 |
| 2 | struct | 3/3 | 443 | 122.06 | 169.05 | 0.146 |
| 3 | struct | 3/3 | 464 | 127.84 | 180.59 | 0.263 |
| 4 | struct | 3/3 | 440 | 121.23 | 164.35 | 0.241 |
| 5 | struct | 3/3 | 445 | 122.61 | 173.76 | 0.262 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 304.90333333333336, "power_w_max": 415.35, "memory_used_mib_max": 21730.0, "util_pct_mean": 72.66666666666667, "energy_j_sampled": 1153.02961}}, "energy_j_sampled_total": 1153.02961, "j_per_completion_token": 0.42752302929180575, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
