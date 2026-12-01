# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.35 s, aggregate completion 352.37 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.297 | 0.159 | 0.557 | 0.593 | 0.601 |
| queue_s | 3 | 0.025 | 0.025 | 0.027 | 0.027 | 0.027 |
| itl_ms | 1512 | 2.282 | 0.044 | 8.104 | 13.954 | 31.923 |
| tpot_ms | 3 | 2.259 | 2.413 | 2.558 | 2.571 | 2.574 |
| completion_s | 3 | 1.448 | 1.382 | 1.863 | 1.906 | 1.917 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 352.37 | 442.67 | 0.159 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 329.4866666666667, "power_w_max": 428.54, "memory_used_mib_max": 21430.0, "util_pct_mean": 86.33333333333333, "energy_j_sampled": 1493.7248350000002}}, "energy_j_sampled_total": 1493.7248350000002, "j_per_completion_token": 0.9750162108355093, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.66 s, aggregate completion 266.00 tok/s, tokens prompt 1059 cached 135 completion 441

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.073 | 0.072 | 0.075 | 0.076 | 0.076 |
| queue_s | 3 | 0.019 | 0.018 | 0.023 | 0.024 | 0.024 |
| itl_ms | 411 | 3.481 | 0.033 | 7.358 | 14.924 | 641.634 |
| tpot_ms | 3 | 3.280 | 2.488 | 4.632 | 4.823 | 4.871 |
| completion_s | 3 | 0.552 | 0.456 | 0.758 | 0.785 | 0.792 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 441 | 266.00 | 304.42 | 0.072 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 272.24, "power_w_max": 328.01, "memory_used_mib_max": 21278.0, "util_pct_mean": 18.0, "energy_j_sampled": 457.63544}}, "energy_j_sampled_total": 457.63544, "j_per_completion_token": 1.0377220861678005, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.74 s, aggregate completion 613.38 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.360 | 0.275 | 3.588 | 3.589 | 3.589 |
| queue_s | 18 | 0.036 | 0.029 | 0.067 | 0.069 | 0.069 |
| itl_ms | 8911 | 6.898 | 3.781 | 20.251 | 59.371 | 277.496 |
| tpot_ms | 18 | 6.803 | 7.133 | 8.652 | 9.255 | 9.405 |
| completion_s | 18 | 4.776 | 4.292 | 7.397 | 7.830 | 7.939 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.995

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 103.90 | 152.89 | 0.228 |
| 1 | coding | 3/3 | 1448 | 98.21 | 135.92 | 0.224 |
| 2 | coding | 3/3 | 1456 | 98.75 | 144.37 | 0.312 |
| 3 | coding | 3/3 | 1536 | 104.17 | 155.25 | 0.291 |
| 4 | coding | 3/3 | 1536 | 104.17 | 143.68 | 0.260 |
| 5 | coding | 3/3 | 1536 | 104.17 | 149.48 | 0.385 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 407.02125, "power_w_max": 522.33, "memory_used_mib_max": 22280.0, "util_pct_mean": 79.0, "energy_j_sampled": 6313.44266}}, "energy_j_sampled_total": 6313.44266, "j_per_completion_token": 0.6980807894736841, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.57 s, aggregate completion 752.69 tok/s, tokens prompt 6380 cached 813 completion 2690

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.235 | 0.206 | 0.364 | 0.364 | 0.364 |
| queue_s | 18 | 0.021 | 0.020 | 0.027 | 0.028 | 0.028 |
| itl_ms | 2519 | 6.316 | 3.945 | 16.138 | 64.113 | 227.374 |
| tpot_ms | 18 | 6.030 | 6.252 | 7.221 | 7.644 | 7.750 |
| completion_s | 18 | 1.130 | 1.118 | 1.342 | 1.399 | 1.414 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.991

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 445 | 124.52 | 159.66 | 0.205 |
| 1 | struct | 3/3 | 465 | 130.11 | 158.97 | 0.189 |
| 2 | struct | 3/3 | 443 | 123.96 | 170.45 | 0.202 |
| 3 | struct | 3/3 | 462 | 129.27 | 180.69 | 0.225 |
| 4 | struct | 3/3 | 440 | 123.12 | 159.89 | 0.207 |
| 5 | struct | 3/3 | 435 | 121.72 | 167.08 | 0.212 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 311.8, "power_w_max": 418.24, "memory_used_mib_max": 21621.0, "util_pct_mean": 49.0, "energy_j_sampled": 1155.96382}}, "energy_j_sampled_total": 1155.96382, "j_per_completion_token": 0.42972632713754644, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
