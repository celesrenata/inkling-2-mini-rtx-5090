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

# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.39 s, aggregate completion 675.40 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.261 | 0.269 | 3.325 | 3.326 | 3.327 |
| queue_s | 18 | 0.035 | 0.029 | 0.068 | 0.069 | 0.070 |
| itl_ms | 8911 | 6.167 | 3.762 | 17.782 | 40.323 | 230.446 |
| tpot_ms | 18 | 6.084 | 6.092 | 7.618 | 8.179 | 8.319 |
| completion_s | 18 | 4.316 | 3.689 | 7.030 | 7.464 | 7.573 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.986

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 114.41 | 171.78 | 0.308 |
| 1 | coding | 3/3 | 1448 | 108.14 | 152.65 | 0.197 |
| 2 | coding | 3/3 | 1456 | 108.73 | 160.94 | 0.286 |
| 3 | coding | 3/3 | 1536 | 114.71 | 177.75 | 0.270 |
| 4 | coding | 3/3 | 1536 | 114.71 | 158.89 | 0.211 |
| 5 | coding | 3/3 | 1536 | 114.71 | 164.34 | 0.208 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 414.17, "power_w_max": 540.72, "memory_used_mib_max": 20286.0, "util_pct_mean": 92.375, "energy_j_sampled": 5832.52218}}, "energy_j_sampled_total": 5832.52218, "j_per_completion_token": 0.6449051503759399, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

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
