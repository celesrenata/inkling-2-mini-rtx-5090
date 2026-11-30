# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.62 s, aggregate completion 332.40 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.280 | 0.131 | 0.534 | 0.570 | 0.579 |
| queue_s | 3 | 0.026 | 0.024 | 0.030 | 0.030 | 0.030 |
| itl_ms | 1511 | 2.499 | 0.056 | 7.950 | 11.770 | 21.768 |
| tpot_ms | 3 | 2.465 | 2.526 | 2.774 | 2.796 | 2.802 |
| completion_s | 3 | 1.540 | 1.422 | 1.952 | 1.999 | 2.011 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 332.40 | 405.69 | 0.131 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 357.125, "power_w_max": 428.37, "memory_used_mib_max": 20776.0, "util_pct_mean": 77.5, "energy_j_sampled": 1644.38074}}, "energy_j_sampled_total": 1644.38074, "j_per_completion_token": 1.0705603776041668, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.29 s, aggregate completion 326.92 tok/s, tokens prompt 971 cached 111 completion 421

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.071 | 0.068 | 0.076 | 0.077 | 0.077 |
| queue_s | 3 | 0.017 | 0.016 | 0.022 | 0.023 | 0.023 |
| itl_ms | 391 | 2.707 | 0.111 | 8.576 | 14.096 | 16.181 |
| tpot_ms | 3 | 2.572 | 2.585 | 2.686 | 2.695 | 2.698 |
| completion_s | 3 | 0.429 | 0.417 | 0.454 | 0.457 | 0.458 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 421 | 326.92 | 388.78 | 0.068 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 231.27, "power_w_max": 391.3, "memory_used_mib_max": 20684.0, "util_pct_mean": 46.5, "energy_j_sampled": 302.9637}}, "energy_j_sampled_total": 302.9637, "j_per_completion_token": 0.7196287410926366, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.12 s, aggregate completion 549.96 tok/s, tokens prompt 118617 cached 65573 completion 6116

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.869 | 0.212 | 2.206 | 2.209 | 2.209 |
| queue_s | 12 | 0.040 | 0.031 | 0.068 | 0.069 | 0.069 |
| itl_ms | 6033 | 5.189 | 3.898 | 14.563 | 20.101 | 632.835 |
| tpot_ms | 12 | 5.134 | 5.068 | 6.379 | 6.437 | 6.452 |
| completion_s | 12 | 3.478 | 3.249 | 5.006 | 5.406 | 5.506 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.996, prefill tok/s 0.991

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 138.12 | 195.79 | 0.186 |
| 1 | coding | 3/3 | 1508 | 135.60 | 176.14 | 0.194 |
| 2 | coding | 3/3 | 1536 | 138.12 | 201.90 | 0.215 |
| 3 | coding | 3/3 | 1536 | 138.12 | 208.77 | 0.276 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 355.74285714285713, "power_w_max": 555.26, "memory_used_mib_max": 21496.0, "util_pct_mean": 57.57142857142857, "energy_j_sampled": 4667.10485}}, "energy_j_sampled_total": 4667.10485, "j_per_completion_token": 0.7630975882930019, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.60 s, aggregate completion 637.60 tok/s, tokens prompt 3866 cached 426 completion 1656

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.171 | 0.145 | 0.256 | 0.256 | 0.256 |
| queue_s | 12 | 0.021 | 0.020 | 0.025 | 0.025 | 0.025 |
| itl_ms | 1536 | 5.143 | 3.734 | 13.749 | 57.983 | 115.187 |
| tpot_ms | 12 | 4.839 | 4.683 | 5.816 | 5.928 | 5.955 |
| completion_s | 12 | 0.835 | 0.830 | 0.970 | 0.971 | 0.971 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.999, prefill tok/s 0.988

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 424 | 163.25 | 199.56 | 0.106 |
| 1 | struct | 3/3 | 421 | 162.10 | 205.36 | 0.160 |
| 2 | struct | 3/3 | 400 | 154.01 | 210.07 | 0.128 |
| 3 | struct | 3/3 | 411 | 158.25 | 211.88 | 0.145 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 312.51666666666665, "power_w_max": 430.26, "memory_used_mib_max": 21100.0, "util_pct_mean": 74.33333333333333, "energy_j_sampled": 740.10663}}, "energy_j_sampled_total": 740.10663, "j_per_completion_token": 0.44692429347826085, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
