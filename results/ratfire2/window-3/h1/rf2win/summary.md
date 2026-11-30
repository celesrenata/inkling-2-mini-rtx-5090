# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 3.75 s, aggregate completion 349.83 tok/s, tokens prompt 29568 cached 16384 completion 1313

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.314 | 0.152 | 0.594 | 0.633 | 0.643 |
| queue_s | 3 | 0.030 | 0.029 | 0.033 | 0.033 | 0.033 |
| itl_ms | 1293 | 2.170 | 0.024 | 8.910 | 16.841 | 33.990 |
| tpot_ms | 3 | 2.198 | 2.319 | 2.485 | 2.499 | 2.503 |
| completion_s | 3 | 1.251 | 1.337 | 1.361 | 1.364 | 1.364 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1313 | 349.83 | 466.03 | 0.152 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 314.61333333333334, "power_w_max": 421.11, "memory_used_mib_max": 18938.0, "util_pct_mean": 59.333333333333336, "energy_j_sampled": 1262.2560549999998}}, "energy_j_sampled_total": 1262.2560549999998, "j_per_completion_token": 0.9613526694592535, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.19 s, aggregate completion 320.13 tok/s, tokens prompt 971 cached 111 completion 382

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.075 | 0.073 | 0.078 | 0.078 | 0.079 |
| queue_s | 3 | 0.019 | 0.018 | 0.022 | 0.023 | 0.023 |
| itl_ms | 355 | 2.625 | 0.047 | 8.454 | 15.844 | 31.006 |
| tpot_ms | 3 | 2.553 | 2.547 | 2.611 | 2.617 | 2.619 |
| completion_s | 3 | 0.397 | 0.402 | 0.410 | 0.411 | 0.411 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 382 | 320.13 | 391.76 | 0.073 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 229.01999999999998, "power_w_max": 389.44, "memory_used_mib_max": 18846.0, "util_pct_mean": 43.0, "energy_j_sampled": 277.57223999999997}}, "energy_j_sampled_total": 277.57223999999997, "j_per_completion_token": 0.7266289005235601, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.86 s, aggregate completion 543.70 tok/s, tokens prompt 118617 cached 65573 completion 5905

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.958 | 0.194 | 2.484 | 2.485 | 2.485 |
| queue_s | 12 | 0.039 | 0.034 | 0.071 | 0.073 | 0.073 |
| itl_ms | 5820 | 4.718 | 0.074 | 14.048 | 20.541 | 194.543 |
| tpot_ms | 12 | 4.651 | 4.621 | 6.086 | 6.386 | 6.461 |
| completion_s | 12 | 3.248 | 2.887 | 5.165 | 5.381 | 5.434 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.995, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1313 | 120.89 | 223.99 | 0.192 |
| 1 | coding | 3/3 | 1520 | 139.95 | 210.79 | 0.195 |
| 2 | coding | 3/3 | 1536 | 141.43 | 235.87 | 0.193 |
| 3 | coding | 3/3 | 1536 | 141.43 | 192.97 | 0.240 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 401.3566666666666, "power_w_max": 569.29, "memory_used_mib_max": 19670.0, "util_pct_mean": 66.33333333333333, "energy_j_sampled": 4757.223325}}, "energy_j_sampled_total": 4757.223325, "j_per_completion_token": 0.8056263039796783, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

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
