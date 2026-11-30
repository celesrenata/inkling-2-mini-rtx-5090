# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.86 s, aggregate completion 559.38 tok/s, tokens prompt 3866 cached 426 completion 1600

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.210 | 0.188 | 0.315 | 0.315 | 0.315 |
| queue_s | 12 | 0.023 | 0.023 | 0.028 | 0.029 | 0.029 |
| itl_ms | 1486 | 5.791 | 3.373 | 15.148 | 68.872 | 165.120 |
| tpot_ms | 12 | 5.453 | 5.452 | 6.480 | 6.659 | 6.703 |
| completion_s | 12 | 0.933 | 0.943 | 1.132 | 1.219 | 1.240 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.987

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 141.24 | 175.11 | 0.128 |
| 1 | struct | 3/3 | 407 | 142.29 | 183.48 | 0.193 |
| 2 | struct | 3/3 | 390 | 136.35 | 178.07 | 0.168 |
| 3 | struct | 3/3 | 399 | 139.49 | 197.14 | 0.193 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 362.69666666666666, "power_w_max": 496.71, "memory_used_mib_max": 15160.0, "util_pct_mean": 66.66666666666667, "energy_j_sampled": 990.40648}}, "energy_j_sampled_total": 990.40648, "j_per_completion_token": 0.61900405, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
