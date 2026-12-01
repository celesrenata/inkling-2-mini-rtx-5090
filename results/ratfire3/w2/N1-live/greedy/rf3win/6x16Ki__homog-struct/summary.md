# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.55 s, aggregate completion 760.42 tok/s, tokens prompt 6380 cached 813 completion 2698

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.220 | 0.177 | 0.355 | 0.356 | 0.357 |
| queue_s | 18 | 0.020 | 0.021 | 0.025 | 0.025 | 0.025 |
| itl_ms | 2527 | 6.344 | 3.998 | 16.065 | 69.840 | 167.206 |
| tpot_ms | 18 | 6.058 | 6.238 | 7.135 | 7.459 | 7.541 |
| completion_s | 18 | 1.122 | 1.115 | 1.351 | 1.379 | 1.386 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.978

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 443 | 124.86 | 160.66 | 0.208 |
| 1 | struct | 3/3 | 464 | 130.78 | 159.23 | 0.195 |
| 2 | struct | 3/3 | 444 | 125.14 | 169.00 | 0.168 |
| 3 | struct | 3/3 | 462 | 130.21 | 179.56 | 0.123 |
| 4 | struct | 3/3 | 440 | 124.01 | 155.49 | 0.122 |
| 5 | struct | 3/3 | 445 | 125.42 | 168.51 | 0.168 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 306.79, "power_w_max": 425.84, "memory_used_mib_max": 19942.0, "util_pct_mean": 65.33333333333333, "energy_j_sampled": 1125.511025}}, "energy_j_sampled_total": 1125.511025, "j_per_completion_token": 0.4171649462564863, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
