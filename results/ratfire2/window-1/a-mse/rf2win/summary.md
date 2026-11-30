# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.42 s, aggregate completion 347.63 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.292 | 0.172 | 0.534 | 0.567 | 0.575 |
| queue_s | 3 | 0.039 | 0.028 | 0.060 | 0.063 | 0.064 |
| itl_ms | 1515 | 2.337 | 0.053 | 7.927 | 11.851 | 25.963 |
| tpot_ms | 3 | 2.310 | 2.173 | 2.795 | 2.850 | 2.864 |
| completion_s | 3 | 1.472 | 1.240 | 1.958 | 2.022 | 2.038 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 347.63 | 432.97 | 0.172 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 338.34250000000003, "power_w_max": 406.32, "memory_used_mib_max": 18956.0, "util_pct_mean": 56.5, "energy_j_sampled": 1578.4404949999998}}, "energy_j_sampled_total": 1578.4404949999998, "j_per_completion_token": 1.0276305305989581, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.26 s, aggregate completion 322.70 tok/s, tokens prompt 971 cached 111 completion 405

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.070 | 0.070 | 0.073 | 0.074 | 0.074 |
| queue_s | 3 | 0.017 | 0.017 | 0.020 | 0.020 | 0.020 |
| itl_ms | 375 | 2.723 | 0.068 | 8.081 | 14.753 | 22.190 |
| tpot_ms | 3 | 2.594 | 2.585 | 2.610 | 2.612 | 2.612 |
| completion_s | 3 | 0.418 | 0.435 | 0.438 | 0.438 | 0.438 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 405 | 322.70 | 385.44 | 0.070 |

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 278.32500000000005, "power_w_max": 380.79, "memory_used_mib_max": 18868.0, "util_pct_mean": 88.5, "energy_j_sampled": 349.57620000000014}}, "energy_j_sampled_total": 349.57620000000014, "j_per_completion_token": 0.8631511111111114, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: /metrics unreachable (TimeoutError): no server metrics for this cell
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.00 s, aggregate completion 591.89 tok/s, tokens prompt 118617 cached 65573 completion 5921

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.857 | 0.176 | 2.221 | 2.221 | 2.221 |
| queue_s | 12 | 0.032 | 0.029 | 0.049 | 0.062 | 0.065 |
| itl_ms | 5835 | 4.753 | 1.864 | 14.003 | 19.768 | 142.894 |
| tpot_ms | 12 | 4.714 | 5.094 | 6.014 | 6.324 | 6.401 |
| completion_s | 12 | 3.170 | 3.022 | 5.109 | 5.416 | 5.492 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.992, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 153.55 | 206.31 | 0.180 |
| 1 | coding | 3/3 | 1313 | 131.25 | 189.56 | 0.172 |
| 2 | coding | 3/3 | 1536 | 153.55 | 243.19 | 0.215 |
| 3 | coding | 3/3 | 1536 | 153.55 | 215.54 | 0.169 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 404.1333333333334, "power_w_max": 546.62, "memory_used_mib_max": 19634.0, "util_pct_mean": 82.66666666666667, "energy_j_sampled": 4341.47102}}, "energy_j_sampled_total": 4341.47102, "j_per_completion_token": 0.7332327343354164, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.51 s, aggregate completion 644.27 tok/s, tokens prompt 3866 cached 426 completion 1614

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.152 | 0.108 | 0.244 | 0.245 | 0.245 |
| queue_s | 12 | 0.021 | 0.021 | 0.024 | 0.024 | 0.025 |
| itl_ms | 1503 | 5.097 | 3.727 | 13.177 | 57.730 | 121.836 |
| tpot_ms | 12 | 4.839 | 4.864 | 5.847 | 6.166 | 6.246 |
| completion_s | 12 | 0.800 | 0.766 | 0.986 | 1.014 | 1.021 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 405 | 161.67 | 196.48 | 0.108 |
| 1 | struct | 3/3 | 411 | 164.06 | 200.41 | 0.109 |
| 2 | struct | 3/3 | 401 | 160.07 | 224.08 | 0.113 |
| 3 | struct | 3/3 | 397 | 158.47 | 205.77 | 0.103 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 309.4266666666667, "power_w_max": 427.87, "memory_used_mib_max": 19264.0, "util_pct_mean": 64.33333333333333, "energy_j_sampled": 691.6366499999999}}, "energy_j_sampled_total": 691.6366499999999, "j_per_completion_token": 0.42852332713754643, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
