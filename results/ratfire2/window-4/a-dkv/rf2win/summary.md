# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.40 s, aggregate completion 348.84 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.278 | 0.133 | 0.526 | 0.560 | 0.569 |
| queue_s | 3 | 0.027 | 0.026 | 0.030 | 0.031 | 0.031 |
| itl_ms | 1515 | 2.355 | 0.052 | 8.094 | 12.736 | 23.847 |
| tpot_ms | 3 | 2.328 | 2.176 | 2.803 | 2.859 | 2.873 |
| completion_s | 3 | 1.467 | 1.244 | 1.958 | 2.021 | 2.037 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 348.84 | 429.61 | 0.133 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 287.9525, "power_w_max": 417.77, "memory_used_mib_max": 18928.0, "util_pct_mean": 54.25, "energy_j_sampled": 1789.0205349999999}}, "energy_j_sampled_total": 1789.0205349999999, "j_per_completion_token": 1.1647269108072915, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.26 s, aggregate completion 320.95 tok/s, tokens prompt 971 cached 111 completion 405

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.073 | 0.072 | 0.076 | 0.077 | 0.077 |
| queue_s | 3 | 0.019 | 0.019 | 0.021 | 0.022 | 0.022 |
| itl_ms | 375 | 2.732 | 0.060 | 8.488 | 13.904 | 22.317 |
| tpot_ms | 3 | 2.596 | 2.612 | 2.633 | 2.634 | 2.635 |
| completion_s | 3 | 0.420 | 0.430 | 0.444 | 0.445 | 0.445 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 405 | 320.95 | 385.44 | 0.072 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 226.315, "power_w_max": 376.8, "memory_used_mib_max": 18856.0, "util_pct_mean": 28.5, "energy_j_sampled": 291.04109}}, "energy_j_sampled_total": 291.04109, "j_per_completion_token": 0.718619975308642, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.03 s, aggregate completion 590.20 tok/s, tokens prompt 118617 cached 65573 completion 5921

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.855 | 0.181 | 2.208 | 2.208 | 2.209 |
| queue_s | 12 | 0.037 | 0.031 | 0.069 | 0.069 | 0.069 |
| itl_ms | 5835 | 4.775 | 1.814 | 14.035 | 19.745 | 140.189 |
| tpot_ms | 12 | 4.736 | 5.116 | 6.027 | 6.334 | 6.410 |
| completion_s | 12 | 3.178 | 3.014 | 5.089 | 5.404 | 5.483 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.993, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 153.11 | 205.01 | 0.174 |
| 1 | coding | 3/3 | 1313 | 130.88 | 190.32 | 0.181 |
| 2 | coding | 3/3 | 1536 | 153.11 | 238.65 | 0.177 |
| 3 | coding | 3/3 | 1536 | 153.11 | 216.04 | 0.202 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 409.955, "power_w_max": 539.9, "memory_used_mib_max": 19558.0, "util_pct_mean": 82.66666666666667, "energy_j_sampled": 4398.615139999999}}, "energy_j_sampled_total": 4398.615139999999, "j_per_completion_token": 0.7428838270562403, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.50 s, aggregate completion 645.19 tok/s, tokens prompt 3866 cached 426 completion 1615

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.170 | 0.149 | 0.253 | 0.256 | 0.257 |
| queue_s | 12 | 0.049 | 0.050 | 0.061 | 0.062 | 0.062 |
| itl_ms | 1504 | 4.989 | 0.018 | 19.844 | 56.871 | 141.017 |
| tpot_ms | 12 | 4.696 | 4.900 | 5.443 | 5.469 | 5.475 |
| completion_s | 12 | 0.798 | 0.769 | 0.951 | 0.974 | 0.979 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.992

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 407 | 162.60 | 202.76 | 0.148 |
| 1 | struct | 3/3 | 411 | 164.20 | 212.76 | 0.150 |
| 2 | struct | 3/3 | 400 | 159.80 | 221.94 | 0.106 |
| 3 | struct | 3/3 | 397 | 158.60 | 213.72 | 0.176 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 310.38, "power_w_max": 431.59, "memory_used_mib_max": 19224.0, "util_pct_mean": 61.0, "energy_j_sampled": 692.3538000000001}}, "energy_j_sampled_total": 692.3538000000001, "j_per_completion_token": 0.4287020433436533, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
