# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.20 s, aggregate completion 295.39 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.356 | 0.151 | 0.741 | 0.793 | 0.806 |
| queue_s | 3 | 0.055 | 0.063 | 0.070 | 0.071 | 0.071 |
| itl_ms | 1518 | 2.718 | 0.064 | 8.030 | 12.637 | 28.055 |
| tpot_ms | 3 | 2.694 | 2.669 | 2.822 | 2.836 | 2.839 |
| completion_s | 3 | 1.733 | 1.602 | 2.070 | 2.111 | 2.122 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 295.39 | 371.20 | 0.151 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 309.5125, "power_w_max": 394.93, "memory_used_mib_max": 20826.0, "util_pct_mean": 75.25, "energy_j_sampled": 1668.0021000000002}}, "energy_j_sampled_total": 1668.0021000000002, "j_per_completion_token": 1.0859388671875, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.31 s, aggregate completion 308.02 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.076 | 0.076 | 0.080 | 0.080 | 0.080 |
| queue_s | 3 | 0.017 | 0.017 | 0.019 | 0.019 | 0.020 |
| itl_ms | 380 | 2.840 | 0.059 | 9.244 | 16.239 | 24.111 |
| tpot_ms | 3 | 2.697 | 2.715 | 2.744 | 2.747 | 2.747 |
| completion_s | 3 | 0.437 | 0.438 | 0.448 | 0.449 | 0.449 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 308.02 | 370.85 | 0.076 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 202.35000000000002, "power_w_max": 333.29, "memory_used_mib_max": 20690.0, "util_pct_mean": 3.0, "energy_j_sampled": 270.54195000000004}}, "energy_j_sampled_total": 270.54195000000004, "j_per_completion_token": 0.669658292079208, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.16 s, aggregate completion 471.07 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.093 | 0.172 | 2.962 | 2.963 | 2.963 |
| queue_s | 12 | 0.043 | 0.036 | 0.070 | 0.070 | 0.071 |
| itl_ms | 5176 | 5.314 | 4.412 | 14.310 | 19.852 | 182.998 |
| tpot_ms | 12 | 5.293 | 5.324 | 6.400 | 6.623 | 6.679 |
| completion_s | 12 | 3.393 | 3.196 | 5.681 | 5.696 | 5.700 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.989

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 137.64 | 196.18 | 0.200 |
| 1 | coding | 3/3 | 1317 | 118.01 | 181.77 | 0.153 |
| 2 | coding | 3/3 | 1315 | 117.84 | 191.02 | 0.155 |
| 3 | coding | 3/3 | 1089 | 97.58 | 191.17 | 0.163 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 385.7342857142857, "power_w_max": 539.32, "memory_used_mib_max": 21566.0, "util_pct_mean": 90.57142857142857, "energy_j_sampled": 4583.92257}}, "energy_j_sampled_total": 4583.92257, "j_per_completion_token": 0.8719654879208674, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.76 s, aggregate completion 583.19 tok/s, tokens prompt 5170 cached 429 completion 1607

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.195 | 0.211 | 0.265 | 0.265 | 0.265 |
| queue_s | 12 | 0.028 | 0.025 | 0.042 | 0.043 | 0.043 |
| itl_ms | 1502 | 5.551 | 0.044 | 18.241 | 57.282 | 117.082 |
| tpot_ms | 12 | 5.255 | 5.091 | 6.128 | 6.369 | 6.429 |
| completion_s | 12 | 0.894 | 0.882 | 1.038 | 1.149 | 1.177 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 0.938

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 146.61 | 202.88 | 0.223 |
| 1 | struct | 3/3 | 394 | 142.98 | 198.06 | 0.211 |
| 2 | struct | 3/3 | 407 | 147.70 | 179.32 | 0.120 |
| 3 | struct | 3/3 | 402 | 145.89 | 182.49 | 0.108 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 304.78000000000003, "power_w_max": 422.15, "memory_used_mib_max": 21014.0, "util_pct_mean": 67.0, "energy_j_sampled": 787.5897749999999}}, "energy_j_sampled_total": 787.5897749999999, "j_per_completion_token": 0.49009942439327936, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
