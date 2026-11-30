# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.65 s, aggregate completion 602.74 tok/s, tokens prompt 3866 cached 426 completion 1598

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.170 | 0.139 | 0.261 | 0.262 | 0.262 |
| queue_s | 12 | 0.022 | 0.021 | 0.030 | 0.033 | 0.033 |
| itl_ms | 1487 | 5.381 | 2.946 | 14.977 | 63.613 | 135.544 |
| tpot_ms | 12 | 5.097 | 5.031 | 6.394 | 6.655 | 6.721 |
| completion_s | 12 | 0.842 | 0.789 | 1.016 | 1.041 | 1.048 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 1.000, prefill tok/s 0.990

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 383 | 144.46 | 196.99 | 0.109 |
| 1 | struct | 3/3 | 419 | 158.04 | 195.99 | 0.159 |
| 2 | struct | 3/3 | 402 | 151.63 | 198.80 | 0.181 |
| 3 | struct | 3/3 | 394 | 148.61 | 194.62 | 0.113 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 334.0466666666667, "power_w_max": 447.34, "memory_used_mib_max": 19296.0, "util_pct_mean": 82.66666666666667, "energy_j_sampled": 831.61911}}, "energy_j_sampled_total": 831.61911, "j_per_completion_token": 0.5204124593241551, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
