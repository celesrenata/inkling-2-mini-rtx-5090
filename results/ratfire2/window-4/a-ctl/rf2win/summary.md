# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.41 s, aggregate completion 348.47 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.488 | 0.572 | 0.740 | 0.754 | 0.758 |
| queue_s | 3 | 0.025 | 0.025 | 0.027 | 0.027 | 0.027 |
| itl_ms | 1515 | 1.942 | 0.030 | 7.397 | 11.001 | 23.026 |
| tpot_ms | 3 | 1.920 | 1.915 | 2.779 | 2.856 | 2.875 |
| completion_s | 3 | 1.469 | 1.253 | 1.963 | 2.026 | 2.042 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 348.47 | 520.93 | 0.572 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 103.63499999999999, "power_w_max": 134.81, "memory_used_mib_max": 18956.0, "util_pct_mean": 43.5, "energy_j_sampled": 747.6228899999999}}, "energy_j_sampled_total": 747.6228899999999, "j_per_completion_token": 0.48673365234374993, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.24 s, aggregate completion 327.48 tok/s, tokens prompt 971 cached 111 completion 405

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.072 | 0.073 | 0.074 | 0.074 | 0.074 |
| queue_s | 3 | 0.020 | 0.021 | 0.022 | 0.023 | 0.023 |
| itl_ms | 375 | 2.646 | 0.068 | 7.892 | 14.924 | 19.423 |
| tpot_ms | 3 | 2.531 | 2.480 | 2.663 | 2.679 | 2.683 |
| completion_s | 3 | 0.412 | 0.412 | 0.448 | 0.451 | 0.452 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 405 | 327.48 | 394.67 | 0.073 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 225.54, "power_w_max": 380.64, "memory_used_mib_max": 18864.0, "util_pct_mean": 39.5, "energy_j_sampled": 283.27824}}, "energy_j_sampled_total": 283.27824, "j_per_completion_token": 0.6994524444444444, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.07 s, aggregate completion 588.09 tok/s, tokens prompt 118617 cached 65573 completion 5921

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.872 | 0.212 | 2.206 | 2.207 | 2.208 |
| queue_s | 12 | 0.047 | 0.040 | 0.070 | 0.071 | 0.071 |
| itl_ms | 5837 | 4.800 | 1.641 | 14.093 | 20.449 | 120.737 |
| tpot_ms | 12 | 4.766 | 5.081 | 6.034 | 6.347 | 6.425 |
| completion_s | 12 | 3.208 | 2.996 | 5.089 | 5.411 | 5.491 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.992, prefill tok/s 0.995

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 152.56 | 205.28 | 0.211 |
| 1 | coding | 3/3 | 1313 | 130.41 | 189.16 | 0.185 |
| 2 | coding | 3/3 | 1536 | 152.56 | 241.59 | 0.303 |
| 3 | coding | 3/3 | 1536 | 152.56 | 209.93 | 0.213 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 401.6016666666667, "power_w_max": 535.48, "memory_used_mib_max": 19674.0, "util_pct_mean": 81.66666666666667, "energy_j_sampled": 4334.17865}}, "energy_j_sampled_total": 4334.17865, "j_per_completion_token": 0.7320011231210943, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.50 s, aggregate completion 644.13 tok/s, tokens prompt 3866 cached 426 completion 1613

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.158 | 0.117 | 0.250 | 0.251 | 0.251 |
| queue_s | 12 | 0.021 | 0.021 | 0.026 | 0.028 | 0.028 |
| itl_ms | 1502 | 5.012 | 3.062 | 13.973 | 57.213 | 110.567 |
| tpot_ms | 12 | 4.762 | 4.673 | 5.768 | 6.105 | 6.189 |
| completion_s | 12 | 0.795 | 0.754 | 0.979 | 0.997 | 1.002 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 406 | 162.13 | 199.07 | 0.115 |
| 1 | struct | 3/3 | 411 | 164.13 | 201.58 | 0.118 |
| 2 | struct | 3/3 | 400 | 159.73 | 226.30 | 0.116 |
| 3 | struct | 3/3 | 396 | 158.14 | 213.68 | 0.141 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 308.4066666666667, "power_w_max": 427.27, "memory_used_mib_max": 19290.0, "util_pct_mean": 65.33333333333333, "energy_j_sampled": 688.519965}}, "energy_j_sampled_total": 688.519965, "j_per_completion_token": 0.42685676689398633, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
