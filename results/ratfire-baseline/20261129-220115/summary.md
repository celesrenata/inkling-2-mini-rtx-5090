# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 6.01 s, aggregate completion 255.68 tok/s, tokens prompt 39672 cached 46 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.729 | 0.715 | 0.756 | 0.759 | 0.760 |
| queue_s | 3 | 0.032 | 0.032 | 0.035 | 0.035 | 0.035 |
| itl_ms | 1518 | 2.513 | 0.057 | 7.973 | 13.331 | 28.205 |
| tpot_ms | 3 | 2.491 | 2.417 | 2.765 | 2.796 | 2.803 |
| completion_s | 3 | 2.002 | 1.950 | 2.125 | 2.140 | 2.144 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 255.68 | 401.48 | 0.715 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 379.3325, "power_w_max": 505.16, "memory_used_mib_max": 21154.0, "util_pct_mean": 75.25, "energy_j_sampled": 2491.8931549999998}}, "energy_j_sampled_total": 2491.8931549999998, "j_per_completion_token": 1.6223262727864582, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.34 s, aggregate completion 304.71 tok/s, tokens prompt 1286 cached 69 completion 407

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.085 | 0.083 | 0.089 | 0.090 | 0.090 |
| queue_s | 3 | 0.020 | 0.020 | 0.023 | 0.023 | 0.023 |
| itl_ms | 380 | 2.782 | 0.066 | 8.339 | 15.082 | 22.200 |
| tpot_ms | 3 | 2.671 | 2.692 | 2.759 | 2.765 | 2.767 |
| completion_s | 3 | 0.445 | 0.444 | 0.464 | 0.466 | 0.466 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 407 | 304.71 | 374.67 | 0.083 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 214.92000000000002, "power_w_max": 361.91, "memory_used_mib_max": 21014.0, "util_pct_mean": 11.5, "energy_j_sampled": 292.72104}}, "energy_j_sampled_total": 292.72104, "j_per_completion_token": 0.7192163144963145, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 2x16Ki  mix=homog:coding  (2 agents x 16384 ctx = 32768 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 8.96 s, aggregate completion 267.04 tok/s, tokens prompt 79224 cached 117 completion 2394

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 0.983 | 0.775 | 1.449 | 1.449 | 1.449 |
| queue_s | 6 | 0.040 | 0.036 | 0.056 | 0.060 | 0.061 |
| itl_ms | 2352 | 4.025 | 0.062 | 9.954 | 13.874 | 696.853 |
| tpot_ms | 6 | 4.005 | 3.939 | 5.283 | 5.478 | 5.527 |
| completion_s | 6 | 2.572 | 2.376 | 3.590 | 3.730 | 3.765 |

fairness (Jain): tok/s over wall 0.926, decode tok/s 1.000, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 171.33 | 252.97 | 0.740 |
| 1 | coding | 3/3 | 858 | 95.71 | 246.34 | 0.790 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 369.76, "power_w_max": 506.67, "memory_used_mib_max": 21422.0, "util_pct_mean": 71.33333333333333, "energy_j_sampled": 3582.322685}}, "energy_j_sampled_total": 3582.322685, "j_per_completion_token": 1.4963753905597328, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 2x16Ki  mix=homog:struct  (2 agents x 16384 ctx = 32768 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 1.92 s, aggregate completion 429.40 tok/s, tokens prompt 2573 cached 141 completion 824

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 0.117 | 0.101 | 0.157 | 0.158 | 0.158 |
| queue_s | 6 | 0.019 | 0.019 | 0.023 | 0.023 | 0.024 |
| itl_ms | 770 | 4.005 | 3.904 | 9.901 | 34.102 | 69.480 |
| tpot_ms | 6 | 3.815 | 3.883 | 4.110 | 4.122 | 4.125 |
| completion_s | 6 | 0.637 | 0.623 | 0.715 | 0.729 | 0.733 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 407 | 212.10 | 259.46 | 0.103 |
| 1 | struct | 3/3 | 417 | 217.31 | 264.81 | 0.100 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 260.28, "power_w_max": 405.12, "memory_used_mib_max": 21114.0, "util_pct_mean": 93.0, "energy_j_sampled": 504.94319999999993}}, "energy_j_sampled_total": 504.94319999999993, "j_per_completion_token": 0.6127951456310679, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 3x16Ki  mix=homog:coding  (3 agents x 16384 ctx = 49152 positions)
requests 9: ok 9, errors 0 {}, cancelled 0 {}
wall 12.36 s, aggregate completion 317.93 tok/s, tokens prompt 118782 cached 187 completion 3930

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 9 | 1.516 | 1.414 | 2.159 | 2.160 | 2.160 |
| queue_s | 9 | 0.050 | 0.039 | 0.070 | 0.070 | 0.070 |
| itl_ms | 3866 | 5.004 | 3.838 | 11.726 | 15.635 | 1371.783 |
| tpot_ms | 9 | 4.916 | 3.979 | 7.039 | 7.221 | 7.266 |
| completion_s | 9 | 3.673 | 3.265 | 5.449 | 5.784 | 5.868 |

fairness (Jain): tok/s over wall 0.944, decode tok/s 0.998, prefill tok/s 0.987

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 124.26 | 191.53 | 1.439 |
| 1 | coding | 3/3 | 858 | 69.41 | 212.09 | 1.414 |
| 2 | coding | 3/3 | 1536 | 124.26 | 207.66 | 1.389 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 432.7514285714286, "power_w_max": 551.19, "memory_used_mib_max": 21726.0, "util_pct_mean": 71.28571428571429, "energy_j_sampled": 5777.061375000001}}, "energy_j_sampled_total": 5777.061375000001, "j_per_completion_token": 1.4699901717557255, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 3x16Ki  mix=homog:struct  (3 agents x 16384 ctx = 49152 positions)
requests 9: ok 9, errors 0 {}, cancelled 0 {}
wall 2.41 s, aggregate completion 502.49 tok/s, tokens prompt 3873 cached 210 completion 1210

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 9 | 0.157 | 0.150 | 0.222 | 0.222 | 0.222 |
| queue_s | 9 | 0.020 | 0.020 | 0.022 | 0.022 | 0.022 |
| itl_ms | 1129 | 4.909 | 3.945 | 11.953 | 59.209 | 121.433 |
| tpot_ms | 9 | 4.639 | 4.512 | 5.440 | 5.542 | 5.567 |
| completion_s | 9 | 0.776 | 0.783 | 0.917 | 0.957 | 0.967 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.999, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 408 | 169.43 | 222.46 | 0.160 |
| 1 | struct | 3/3 | 417 | 173.17 | 210.29 | 0.111 |
| 2 | struct | 3/3 | 385 | 159.88 | 213.69 | 0.150 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 315.2966666666667, "power_w_max": 429.37, "memory_used_mib_max": 21248.0, "util_pct_mean": 86.66666666666667, "energy_j_sampled": 692.52819}}, "energy_j_sampled_total": 692.52819, "j_per_completion_token": 0.572337347107438, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.56 s, aggregate completion 370.85 tok/s, tokens prompt 158331 cached 24786 completion 5398

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.478 | 1.123 | 2.838 | 2.839 | 2.840 |
| queue_s | 12 | 0.088 | 0.054 | 0.255 | 0.434 | 0.478 |
| itl_ms | 5308 | 6.665 | 4.203 | 14.007 | 20.104 | 1373.777 |
| tpot_ms | 12 | 6.559 | 6.460 | 10.124 | 10.947 | 11.153 |
| completion_s | 12 | 4.438 | 3.911 | 8.008 | 8.429 | 8.534 |

fairness (Jain): tok/s over wall 0.957, decode tok/s 0.991, prefill tok/s 0.565

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 105.53 | 161.84 | 1.433 |
| 1 | coding | 3/3 | 858 | 58.95 | 158.34 | 0.790 |
| 2 | coding | 3/3 | 1536 | 105.53 | 165.46 | 1.467 |
| 3 | coding | 3/3 | 1468 | 100.85 | 128.77 | 0.183 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 441.1975, "power_w_max": 564.29, "memory_used_mib_max": 21772.0, "util_pct_mean": 74.375, "energy_j_sampled": 6860.08587}}, "energy_j_sampled_total": 6860.08587, "j_per_completion_token": 1.2708569599851798, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.86 s, aggregate completion 568.57 tok/s, tokens prompt 5173 cached 318 completion 1625

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.177 | 0.122 | 0.275 | 0.276 | 0.276 |
| queue_s | 12 | 0.021 | 0.022 | 0.024 | 0.024 | 0.024 |
| itl_ms | 1517 | 5.838 | 4.341 | 13.700 | 67.220 | 108.239 |
| tpot_ms | 12 | 5.568 | 5.749 | 6.523 | 6.579 | 6.593 |
| completion_s | 12 | 0.926 | 0.917 | 1.136 | 1.182 | 1.193 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 1.000, prefill tok/s 0.996

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 407 | 142.40 | 182.46 | 0.122 |
| 1 | struct | 3/3 | 417 | 145.90 | 177.05 | 0.122 |
| 2 | struct | 3/3 | 385 | 134.71 | 176.65 | 0.190 |
| 3 | struct | 3/3 | 416 | 145.55 | 181.97 | 0.121 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 325.43333333333334, "power_w_max": 446.73, "memory_used_mib_max": 21232.0, "util_pct_mean": 73.66666666666667, "energy_j_sampled": 899.545515}}, "energy_j_sampled_total": 899.545515, "j_per_completion_token": 0.5535664707692308, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
