# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 6.09 s, aggregate completion 252.10 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.428 | 0.225 | 0.807 | 0.859 | 0.872 |
| queue_s | 3 | 0.043 | 0.030 | 0.067 | 0.070 | 0.071 |
| itl_ms | 1516 | 3.169 | 0.058 | 9.065 | 12.990 | 637.064 |
| tpot_ms | 3 | 3.135 | 2.927 | 3.726 | 3.797 | 3.815 |
| completion_s | 3 | 2.030 | 1.721 | 2.711 | 2.799 | 2.821 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 252.10 | 319.00 | 0.225 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 170.345, "power_w_max": 245.07, "memory_used_mib_max": 14910.0, "util_pct_mean": 23.5, "energy_j_sampled": 1228.5281400000001}}, "energy_j_sampled_total": 1228.5281400000001, "j_per_completion_token": 0.7998230078125, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.35 s, aggregate completion 295.03 tok/s, tokens prompt 971 cached 111 completion 398

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.087 | 0.088 | 0.089 | 0.089 | 0.089 |
| queue_s | 3 | 0.018 | 0.019 | 0.019 | 0.020 | 0.020 |
| itl_ms | 365 | 2.968 | 0.070 | 9.210 | 17.630 | 20.403 |
| tpot_ms | 3 | 2.747 | 2.651 | 3.049 | 3.085 | 3.093 |
| completion_s | 3 | 0.449 | 0.420 | 0.501 | 0.508 | 0.510 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 398 | 295.03 | 363.56 | 0.088 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 247.48, "power_w_max": 419.63, "memory_used_mib_max": 14822.0, "util_pct_mean": 24.5, "energy_j_sampled": 339.54256}}, "energy_j_sampled_total": 339.54256, "j_per_completion_token": 0.8531220100502512, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 12.80 s, aggregate completion 465.69 tok/s, tokens prompt 118617 cached 65573 completion 5961

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.309 | 0.314 | 3.392 | 3.392 | 3.392 |
| queue_s | 12 | 0.032 | 0.029 | 0.048 | 0.062 | 0.065 |
| itl_ms | 5881 | 5.661 | 4.037 | 15.884 | 21.437 | 178.381 |
| tpot_ms | 12 | 5.591 | 5.267 | 7.155 | 7.379 | 7.435 |
| completion_s | 12 | 4.086 | 3.748 | 6.513 | 6.515 | 6.516 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.986

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 120.00 | 171.15 | 0.228 |
| 1 | coding | 3/3 | 1410 | 110.15 | 172.76 | 0.395 |
| 2 | coding | 3/3 | 1479 | 115.54 | 175.26 | 0.228 |
| 3 | coding | 3/3 | 1536 | 120.00 | 196.67 | 0.398 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 464.19571428571425, "power_w_max": 569.89, "memory_used_mib_max": 15556.0, "util_pct_mean": 82.42857142857143, "energy_j_sampled": 6278.088834999999}}, "energy_j_sampled_total": 6278.088834999999, "j_per_completion_token": 1.0531938995135042, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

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
