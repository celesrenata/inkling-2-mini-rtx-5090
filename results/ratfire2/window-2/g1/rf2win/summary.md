# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.40 s, aggregate completion 284.24 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.625 | 0.810 | 0.869 | 0.874 | 0.875 |
| queue_s | 3 | 0.027 | 0.026 | 0.030 | 0.030 | 0.030 |
| itl_ms | 1518 | 2.320 | 0.030 | 8.593 | 16.124 | 29.763 |
| tpot_ms | 3 | 2.300 | 2.546 | 2.926 | 2.960 | 2.968 |
| completion_s | 3 | 1.801 | 1.708 | 2.130 | 2.167 | 2.176 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 284.24 | 434.79 | 0.810 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 245.43166666666664, "power_w_max": 487.88, "memory_used_mib_max": 14916.0, "util_pct_mean": 48.666666666666664, "energy_j_sampled": 2724.58301}}, "energy_j_sampled_total": 2724.58301, "j_per_completion_token": 1.7738170638020831, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.38 s, aggregate completion 289.69 tok/s, tokens prompt 971 cached 111 completion 400

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.088 | 0.086 | 0.092 | 0.092 | 0.093 |
| queue_s | 3 | 0.020 | 0.020 | 0.021 | 0.021 | 0.021 |
| itl_ms | 370 | 2.989 | 0.069 | 10.008 | 18.967 | 26.835 |
| tpot_ms | 3 | 2.813 | 2.889 | 2.973 | 2.980 | 2.982 |
| completion_s | 3 | 0.460 | 0.444 | 0.499 | 0.504 | 0.506 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 400 | 289.69 | 356.07 | 0.086 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 246.73499999999999, "power_w_max": 416.26, "memory_used_mib_max": 14830.0, "util_pct_mean": 9.0, "energy_j_sampled": 346.90941000000004}}, "energy_j_sampled_total": 346.90941000000004, "j_per_completion_token": 0.8672735250000001, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 13.10 s, aggregate completion 465.45 tok/s, tokens prompt 118617 cached 65573 completion 6097

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.287 | 0.235 | 3.391 | 3.391 | 3.391 |
| queue_s | 12 | 0.043 | 0.030 | 0.072 | 0.073 | 0.073 |
| itl_ms | 6019 | 5.820 | 4.222 | 15.958 | 21.732 | 187.933 |
| tpot_ms | 12 | 5.762 | 5.722 | 7.095 | 7.122 | 7.129 |
| completion_s | 12 | 4.209 | 3.393 | 6.664 | 6.960 | 7.033 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 117.26 | 175.54 | 0.279 |
| 1 | coding | 3/3 | 1536 | 117.26 | 165.83 | 0.238 |
| 2 | coding | 3/3 | 1489 | 113.67 | 181.85 | 0.231 |
| 3 | coding | 3/3 | 1536 | 117.26 | 171.89 | 0.232 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 466.21000000000004, "power_w_max": 572.59, "memory_used_mib_max": 15624.0, "util_pct_mean": 92.57142857142857, "energy_j_sampled": 6488.293885}}, "energy_j_sampled_total": 6488.293885, "j_per_completion_token": 1.0641781015253404, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.77 s, aggregate completion 578.09 tok/s, tokens prompt 3866 cached 426 completion 1601

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.260 | 0.285 | 0.314 | 0.314 | 0.314 |
| queue_s | 12 | 0.024 | 0.022 | 0.031 | 0.031 | 0.031 |
| itl_ms | 1484 | 5.138 | 3.755 | 14.191 | 48.722 | 133.412 |
| tpot_ms | 12 | 4.878 | 4.777 | 6.155 | 6.165 | 6.168 |
| completion_s | 12 | 0.905 | 0.917 | 0.969 | 0.970 | 0.970 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.976

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 402 | 145.15 | 210.01 | 0.275 |
| 1 | struct | 3/3 | 402 | 145.15 | 216.17 | 0.297 |
| 2 | struct | 3/3 | 398 | 143.71 | 203.42 | 0.285 |
| 3 | struct | 3/3 | 399 | 144.07 | 192.35 | 0.285 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 355.0566666666667, "power_w_max": 492.96, "memory_used_mib_max": 15228.0, "util_pct_mean": 61.333333333333336, "energy_j_sampled": 920.28036}}, "energy_j_sampled_total": 920.28036, "j_per_completion_token": 0.5748159650218613, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
