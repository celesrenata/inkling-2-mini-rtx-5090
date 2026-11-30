# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.32 s, aggregate completion 288.76 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.339 | 0.151 | 0.697 | 0.746 | 0.758 |
| queue_s | 3 | 0.043 | 0.030 | 0.069 | 0.072 | 0.073 |
| itl_ms | 1518 | 2.831 | 3.771 | 8.005 | 9.860 | 32.702 |
| tpot_ms | 3 | 2.804 | 2.806 | 2.898 | 2.906 | 2.908 |
| completion_s | 3 | 1.772 | 1.637 | 2.087 | 2.127 | 2.137 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 288.76 | 356.58 | 0.151 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 311.1675, "power_w_max": 397.78, "memory_used_mib_max": 20800.0, "util_pct_mean": 96.25, "energy_j_sampled": 1751.1098699999998}}, "energy_j_sampled_total": 1751.1098699999998, "j_per_completion_token": 1.1400454882812499, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.29 s, aggregate completion 314.11 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.077 | 0.078 | 0.080 | 0.081 | 0.081 |
| queue_s | 3 | 0.019 | 0.015 | 0.024 | 0.025 | 0.025 |
| itl_ms | 380 | 2.774 | 3.398 | 7.796 | 13.786 | 24.068 |
| tpot_ms | 3 | 2.629 | 2.607 | 2.673 | 2.679 | 2.680 |
| completion_s | 3 | 0.428 | 0.435 | 0.441 | 0.442 | 0.442 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 314.11 | 380.34 | 0.078 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 225.195, "power_w_max": 368.68, "memory_used_mib_max": 20634.0, "util_pct_mean": 70.0, "energy_j_sampled": 293.65428}}, "energy_j_sampled_total": 293.65428, "j_per_completion_token": 0.7268670297029703, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.28 s, aggregate completion 466.00 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.106 | 0.206 | 2.962 | 2.963 | 2.963 |
| queue_s | 12 | 0.058 | 0.065 | 0.082 | 0.090 | 0.091 |
| itl_ms | 5176 | 5.412 | 4.731 | 14.112 | 21.775 | 91.478 |
| tpot_ms | 12 | 5.394 | 5.351 | 6.419 | 6.644 | 6.700 |
| completion_s | 12 | 3.448 | 3.234 | 5.696 | 5.703 | 5.705 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.976

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 136.16 | 194.90 | 0.236 |
| 1 | coding | 3/3 | 1317 | 116.74 | 177.97 | 0.153 |
| 2 | coding | 3/3 | 1315 | 116.57 | 187.70 | 0.154 |
| 3 | coding | 3/3 | 1089 | 96.53 | 185.44 | 0.196 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 394.0071428571428, "power_w_max": 541.4, "memory_used_mib_max": 21476.0, "util_pct_mean": 78.14285714285714, "energy_j_sampled": 4788.78806}}, "energy_j_sampled_total": 4788.78806, "j_per_completion_token": 0.9109355259653795, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.70 s, aggregate completion 594.12 tok/s, tokens prompt 5170 cached 429 completion 1606

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.190 | 0.206 | 0.259 | 0.260 | 0.260 |
| queue_s | 12 | 0.023 | 0.024 | 0.026 | 0.026 | 0.026 |
| itl_ms | 1501 | 5.502 | 4.905 | 12.214 | 56.235 | 167.189 |
| tpot_ms | 12 | 5.251 | 5.133 | 5.985 | 5.992 | 5.994 |
| completion_s | 12 | 0.889 | 0.891 | 1.011 | 1.083 | 1.101 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 0.974

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 149.46 | 193.17 | 0.211 |
| 1 | struct | 3/3 | 395 | 146.13 | 190.69 | 0.210 |
| 2 | struct | 3/3 | 405 | 149.83 | 192.64 | 0.201 |
| 3 | struct | 3/3 | 402 | 148.72 | 184.33 | 0.111 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 305.40000000000003, "power_w_max": 421.92, "memory_used_mib_max": 20848.0, "util_pct_mean": 58.666666666666664, "energy_j_sampled": 766.5827400000002}}, "energy_j_sampled_total": 766.5827400000002, "j_per_completion_token": 0.47732424657534256, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
