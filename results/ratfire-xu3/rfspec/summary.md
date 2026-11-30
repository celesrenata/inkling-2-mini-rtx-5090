# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.86 s, aggregate completion 315.86 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.342 | 0.114 | 0.732 | 0.787 | 0.801 |
| queue_s | 3 | 0.046 | 0.038 | 0.063 | 0.066 | 0.066 |
| itl_ms | 1518 | 2.524 | 0.059 | 7.829 | 10.847 | 60.733 |
| tpot_ms | 3 | 2.502 | 2.503 | 2.581 | 2.588 | 2.589 |
| completion_s | 3 | 1.620 | 1.437 | 1.974 | 2.022 | 2.034 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 315.86 | 399.73 | 0.114 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 342.445, "power_w_max": 431.78, "memory_used_mib_max": 20824.0, "util_pct_mean": 83.0, "energy_j_sampled": 1693.01577}}, "energy_j_sampled_total": 1693.01577, "j_per_completion_token": 1.10222380859375, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.23 s, aggregate completion 327.73 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.075 | 0.074 | 0.078 | 0.079 | 0.079 |
| queue_s | 3 | 0.020 | 0.020 | 0.022 | 0.023 | 0.023 |
| itl_ms | 380 | 2.644 | 0.056 | 8.084 | 17.689 | 24.055 |
| tpot_ms | 3 | 2.512 | 2.496 | 2.556 | 2.561 | 2.562 |
| completion_s | 3 | 0.411 | 0.409 | 0.425 | 0.427 | 0.427 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 327.73 | 398.06 | 0.074 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 236.89999999999998, "power_w_max": 394.95, "memory_used_mib_max": 20688.0, "util_pct_mean": 57.0, "energy_j_sampled": 296.8357}}, "energy_j_sampled_total": 296.8357, "j_per_completion_token": 0.7347418316831682, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.49 s, aggregate completion 501.19 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.112 | 0.171 | 2.999 | 3.000 | 3.000 |
| queue_s | 12 | 0.059 | 0.071 | 0.083 | 0.083 | 0.084 |
| itl_ms | 5176 | 4.830 | 4.039 | 13.037 | 19.027 | 140.053 |
| tpot_ms | 12 | 4.801 | 4.828 | 5.816 | 5.932 | 5.961 |
| completion_s | 12 | 3.202 | 2.914 | 5.466 | 5.471 | 5.473 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.993

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 146.44 | 213.94 | 0.187 |
| 1 | coding | 3/3 | 1317 | 125.56 | 199.32 | 0.272 |
| 2 | coding | 3/3 | 1315 | 125.37 | 212.00 | 0.154 |
| 3 | coding | 3/3 | 1089 | 103.82 | 211.52 | 0.155 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 405.70166666666665, "power_w_max": 553.9, "memory_used_mib_max": 21564.0, "util_pct_mean": 68.33333333333333, "energy_j_sampled": 4598.250985}}, "energy_j_sampled_total": 4598.250985, "j_per_completion_token": 0.874691075708579, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.56 s, aggregate completion 628.12 tok/s, tokens prompt 5170 cached 429 completion 1610

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.172 | 0.152 | 0.261 | 0.261 | 0.261 |
| queue_s | 12 | 0.020 | 0.019 | 0.025 | 0.026 | 0.026 |
| itl_ms | 1505 | 5.275 | 4.171 | 12.869 | 58.141 | 73.942 |
| tpot_ms | 12 | 5.046 | 5.052 | 5.740 | 5.892 | 5.929 |
| completion_s | 12 | 0.845 | 0.839 | 1.033 | 1.084 | 1.096 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 157.61 | 201.73 | 0.147 |
| 1 | struct | 3/3 | 395 | 154.10 | 189.92 | 0.117 |
| 2 | struct | 3/3 | 409 | 159.56 | 200.16 | 0.169 |
| 3 | struct | 3/3 | 402 | 156.83 | 200.54 | 0.156 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 330.81, "power_w_max": 457.32, "memory_used_mib_max": 21028.0, "util_pct_mean": 71.33333333333333, "energy_j_sampled": 768.6565150000001}}, "energy_j_sampled_total": 768.6565150000001, "j_per_completion_token": 0.4774264068322982, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
