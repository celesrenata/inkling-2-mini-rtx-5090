# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.62 s, aggregate completion 332.27 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.281 | 0.133 | 0.534 | 0.569 | 0.578 |
| queue_s | 3 | 0.027 | 0.026 | 0.031 | 0.032 | 0.032 |
| itl_ms | 1511 | 2.500 | 0.074 | 7.912 | 11.718 | 22.098 |
| tpot_ms | 3 | 2.464 | 2.486 | 2.788 | 2.814 | 2.821 |
| completion_s | 3 | 1.540 | 1.404 | 1.958 | 2.007 | 2.020 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 332.27 | 405.85 | 0.133 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 339.32, "power_w_max": 424.2, "memory_used_mib_max": 22238.0, "util_pct_mean": 76.25, "energy_j_sampled": 1599.2377500000002}}, "energy_j_sampled_total": 1599.2377500000002, "j_per_completion_token": 1.0411704101562502, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.34 s, aggregate completion 313.19 tok/s, tokens prompt 971 cached 111 completion 421

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.071 | 0.069 | 0.074 | 0.074 | 0.074 |
| queue_s | 3 | 0.016 | 0.015 | 0.018 | 0.018 | 0.018 |
| itl_ms | 391 | 2.837 | 3.522 | 8.171 | 16.198 | 17.977 |
| tpot_ms | 3 | 2.701 | 2.593 | 2.918 | 2.947 | 2.954 |
| completion_s | 3 | 0.447 | 0.429 | 0.485 | 0.490 | 0.491 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 421 | 313.19 | 370.03 | 0.069 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 232.95499999999998, "power_w_max": 365.57, "memory_used_mib_max": 22144.0, "util_pct_mean": 96.0, "energy_j_sampled": 317.51766499999997}}, "energy_j_sampled_total": 317.51766499999997, "j_per_completion_token": 0.7541987292161519, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.57 s, aggregate completion 578.64 tok/s, tokens prompt 118617 cached 65573 completion 6116

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.896 | 0.230 | 2.273 | 2.274 | 2.274 |
| queue_s | 12 | 0.046 | 0.030 | 0.074 | 0.075 | 0.075 |
| itl_ms | 6033 | 5.034 | 1.172 | 14.022 | 19.437 | 638.694 |
| tpot_ms | 12 | 4.982 | 4.897 | 6.426 | 6.474 | 6.486 |
| completion_s | 12 | 3.428 | 2.965 | 5.086 | 5.488 | 5.588 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.987

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 145.32 | 197.41 | 0.183 |
| 1 | coding | 3/3 | 1508 | 142.67 | 191.81 | 0.255 |
| 2 | coding | 3/3 | 1536 | 145.32 | 202.03 | 0.183 |
| 3 | coding | 3/3 | 1536 | 145.32 | 213.42 | 0.285 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 400.52666666666664, "power_w_max": 531.87, "memory_used_mib_max": 22276.0, "util_pct_mean": 78.66666666666667, "energy_j_sampled": 4545.48941}}, "energy_j_sampled_total": 4545.48941, "j_per_completion_token": 0.7432127877697842, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.56 s, aggregate completion 641.82 tok/s, tokens prompt 3866 cached 426 completion 1644

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.162 | 0.134 | 0.247 | 0.247 | 0.247 |
| queue_s | 12 | 0.021 | 0.020 | 0.027 | 0.028 | 0.029 |
| itl_ms | 1524 | 5.102 | 3.803 | 13.657 | 58.936 | 103.250 |
| tpot_ms | 12 | 4.838 | 4.660 | 5.787 | 5.989 | 6.039 |
| completion_s | 12 | 0.821 | 0.805 | 0.983 | 1.011 | 1.017 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 1.000, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 425 | 165.92 | 202.36 | 0.114 |
| 1 | struct | 3/3 | 420 | 163.97 | 203.46 | 0.163 |
| 2 | struct | 3/3 | 400 | 156.16 | 207.22 | 0.115 |
| 3 | struct | 3/3 | 399 | 155.77 | 213.78 | 0.154 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 313.78333333333336, "power_w_max": 432.11, "memory_used_mib_max": 21148.0, "util_pct_mean": 64.33333333333333, "energy_j_sampled": 727.1269000000001}}, "energy_j_sampled_total": 727.1269000000001, "j_per_completion_token": 0.44229130170316305, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
