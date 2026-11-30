# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.05 s, aggregate completion 304.12 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.339 | 0.187 | 0.631 | 0.671 | 0.680 |
| queue_s | 3 | 0.040 | 0.028 | 0.060 | 0.062 | 0.063 |
| itl_ms | 1515 | 2.661 | 0.034 | 7.985 | 11.863 | 629.090 |
| tpot_ms | 3 | 2.630 | 2.621 | 2.843 | 2.863 | 2.868 |
| completion_s | 3 | 1.683 | 1.653 | 1.983 | 2.013 | 2.020 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 304.12 | 380.19 | 0.187 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 230.842, "power_w_max": 429.6, "memory_used_mib_max": 18192.0, "util_pct_mean": 56.2, "energy_j_sampled": 2202.53364}}, "energy_j_sampled_total": 2202.53364, "j_per_completion_token": 1.4339411718750001, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.24 s, aggregate completion 334.30 tok/s, tokens prompt 971 cached 111 completion 414

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.078 | 0.078 | 0.083 | 0.084 | 0.084 |
| queue_s | 3 | 0.021 | 0.023 | 0.024 | 0.024 | 0.024 |
| itl_ms | 387 | 2.563 | 0.047 | 8.544 | 16.393 | 31.945 |
| tpot_ms | 3 | 2.442 | 2.481 | 2.522 | 2.525 | 2.526 |
| completion_s | 3 | 0.412 | 0.411 | 0.420 | 0.421 | 0.421 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 414 | 334.30 | 410.18 | 0.078 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 230.85, "power_w_max": 359.83, "memory_used_mib_max": 18104.0, "util_pct_mean": 59.0, "energy_j_sampled": 290.64014999999995}}, "energy_j_sampled_total": 290.64014999999995, "j_per_completion_token": 0.7020293478260868, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.70 s, aggregate completion 532.31 tok/s, tokens prompt 118617 cached 65573 completion 5695

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.011 | 0.213 | 2.626 | 2.626 | 2.626 |
| queue_s | 12 | 0.040 | 0.032 | 0.070 | 0.071 | 0.071 |
| itl_ms | 5612 | 4.998 | 2.145 | 14.281 | 21.015 | 140.425 |
| tpot_ms | 12 | 4.982 | 4.922 | 6.196 | 6.339 | 6.375 |
| completion_s | 12 | 3.352 | 2.832 | 5.396 | 5.531 | 5.565 |

fairness (Jain): tok/s over wall 0.982, decode tok/s 1.000, prefill tok/s 0.995

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 143.57 | 201.89 | 0.194 |
| 1 | coding | 3/3 | 1087 | 101.60 | 201.36 | 0.195 |
| 2 | coding | 3/3 | 1536 | 143.57 | 205.99 | 0.243 |
| 3 | coding | 3/3 | 1536 | 143.57 | 199.81 | 0.207 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 441.58500000000004, "power_w_max": 567.96, "memory_used_mib_max": 18922.0, "util_pct_mean": 97.83333333333333, "energy_j_sampled": 5026.6254}}, "energy_j_sampled_total": 5026.6254, "j_per_completion_token": 0.882638349429324, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.65 s, aggregate completion 610.12 tok/s, tokens prompt 3866 cached 426 completion 1615

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.180 | 0.153 | 0.271 | 0.271 | 0.271 |
| queue_s | 12 | 0.022 | 0.021 | 0.027 | 0.028 | 0.028 |
| itl_ms | 1504 | 5.340 | 3.700 | 13.846 | 60.980 | 160.002 |
| tpot_ms | 12 | 5.045 | 5.128 | 6.108 | 6.150 | 6.161 |
| completion_s | 12 | 0.855 | 0.870 | 1.045 | 1.110 | 1.126 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.975

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 414 | 156.40 | 208.54 | 0.150 |
| 1 | struct | 3/3 | 405 | 153.00 | 184.43 | 0.101 |
| 2 | struct | 3/3 | 410 | 154.89 | 209.40 | 0.186 |
| 3 | struct | 3/3 | 386 | 145.83 | 191.08 | 0.157 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 326.18666666666667, "power_w_max": 462.61, "memory_used_mib_max": 18526.0, "util_pct_mean": 45.0, "energy_j_sampled": 806.1728500000002}}, "energy_j_sampled_total": 806.1728500000002, "j_per_completion_token": 0.49917823529411776, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
