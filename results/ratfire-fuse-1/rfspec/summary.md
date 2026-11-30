# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.22 s, aggregate completion 294.34 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.343 | 0.114 | 0.736 | 0.791 | 0.805 |
| queue_s | 3 | 0.045 | 0.035 | 0.065 | 0.067 | 0.068 |
| itl_ms | 1518 | 2.754 | 0.071 | 8.057 | 12.605 | 28.313 |
| tpot_ms | 3 | 2.731 | 2.720 | 2.852 | 2.863 | 2.866 |
| completion_s | 3 | 1.739 | 1.575 | 2.081 | 2.126 | 2.137 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 294.34 | 366.14 | 0.114 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 321.4575, "power_w_max": 406.48, "memory_used_mib_max": 20826.0, "util_pct_mean": 81.0, "energy_j_sampled": 1743.4223299999994}}, "energy_j_sampled_total": 1743.4223299999994, "j_per_completion_token": 1.135040579427083, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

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

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.93 s, aggregate completion 481.00 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.093 | 0.197 | 2.929 | 2.930 | 2.930 |
| queue_s | 12 | 0.051 | 0.039 | 0.076 | 0.076 | 0.076 |
| itl_ms | 5176 | 5.183 | 4.411 | 14.266 | 19.219 | 215.382 |
| tpot_ms | 12 | 5.149 | 5.264 | 6.136 | 6.297 | 6.338 |
| completion_s | 12 | 3.335 | 3.117 | 5.617 | 5.630 | 5.633 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 140.54 | 200.09 | 0.194 |
| 1 | coding | 3/3 | 1317 | 120.50 | 185.35 | 0.221 |
| 2 | coding | 3/3 | 1315 | 120.32 | 195.94 | 0.200 |
| 3 | coding | 3/3 | 1089 | 99.64 | 198.77 | 0.193 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 403.7966666666667, "power_w_max": 559.79, "memory_used_mib_max": 21550.0, "util_pct_mean": 95.5, "energy_j_sampled": 4722.29473}}, "energy_j_sampled_total": 4722.29473, "j_per_completion_token": 0.8982869944835457, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.76 s, aggregate completion 582.51 tok/s, tokens prompt 5170 cached 429 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.178 | 0.175 | 0.263 | 0.263 | 0.263 |
| queue_s | 12 | 0.024 | 0.023 | 0.031 | 0.031 | 0.031 |
| itl_ms | 1503 | 5.645 | 4.489 | 13.569 | 59.383 | 127.811 |
| tpot_ms | 12 | 5.362 | 5.481 | 6.202 | 6.418 | 6.472 |
| completion_s | 12 | 0.892 | 0.894 | 1.063 | 1.158 | 1.182 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.978

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 146.35 | 190.39 | 0.197 |
| 1 | struct | 3/3 | 395 | 143.09 | 191.45 | 0.197 |
| 2 | struct | 3/3 | 407 | 147.44 | 176.55 | 0.108 |
| 3 | struct | 3/3 | 402 | 145.63 | 187.92 | 0.113 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 315.03000000000003, "power_w_max": 435.93, "memory_used_mib_max": 21014.0, "util_pct_mean": 61.333333333333336, "energy_j_sampled": 816.636}}, "energy_j_sampled_total": 816.636, "j_per_completion_token": 0.5078582089552238, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
