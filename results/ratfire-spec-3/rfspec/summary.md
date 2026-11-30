# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.67 s, aggregate completion 270.68 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.339 | 0.140 | 0.706 | 0.757 | 0.769 |
| queue_s | 3 | 0.042 | 0.032 | 0.060 | 0.063 | 0.063 |
| itl_ms | 1518 | 3.067 | 3.812 | 7.959 | 9.717 | 28.663 |
| tpot_ms | 3 | 3.037 | 3.109 | 3.126 | 3.128 | 3.128 |
| completion_s | 3 | 1.891 | 1.739 | 2.187 | 2.227 | 2.237 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 270.68 | 329.30 | 0.140 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 331.6875, "power_w_max": 417.45, "memory_used_mib_max": 20794.0, "util_pct_mean": 94.5, "energy_j_sampled": 1994.7540750000003}}, "energy_j_sampled_total": 1994.7540750000003, "j_per_completion_token": 1.2986680175781251, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.36 s, aggregate completion 296.05 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.080 | 0.081 | 0.085 | 0.085 | 0.085 |
| queue_s | 3 | 0.023 | 0.020 | 0.029 | 0.029 | 0.030 |
| itl_ms | 380 | 2.958 | 1.651 | 7.969 | 12.136 | 21.396 |
| tpot_ms | 3 | 2.802 | 2.825 | 2.865 | 2.868 | 2.869 |
| completion_s | 3 | 0.455 | 0.469 | 0.471 | 0.471 | 0.471 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 296.05 | 356.70 | 0.081 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 217.58, "power_w_max": 360.66, "memory_used_mib_max": 20628.0, "util_pct_mean": 3.5, "energy_j_sampled": 301.3483}}, "energy_j_sampled_total": 301.3483, "j_per_completion_token": 0.7459116336633663, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.97 s, aggregate completion 439.27 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.126 | 0.215 | 3.003 | 3.003 | 3.003 |
| queue_s | 12 | 0.064 | 0.071 | 0.089 | 0.095 | 0.096 |
| itl_ms | 5176 | 5.897 | 5.770 | 13.592 | 18.529 | 164.697 |
| tpot_ms | 12 | 5.868 | 6.011 | 6.704 | 6.738 | 6.747 |
| completion_s | 12 | 3.676 | 3.452 | 5.950 | 5.962 | 5.965 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.993

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 128.35 | 179.43 | 0.229 |
| 1 | coding | 3/3 | 1317 | 110.05 | 166.92 | 0.256 |
| 2 | coding | 3/3 | 1315 | 109.88 | 170.26 | 0.181 |
| 3 | coding | 3/3 | 1089 | 91.00 | 167.56 | 0.201 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 406.0485714285714, "power_w_max": 561.81, "memory_used_mib_max": 21414.0, "util_pct_mean": 90.28571428571429, "energy_j_sampled": 5167.740945}}, "energy_j_sampled_total": 5167.740945, "j_per_completion_token": 0.9830209140194026, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.91 s, aggregate completion 553.47 tok/s, tokens prompt 5170 cached 429 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.180 | 0.166 | 0.269 | 0.269 | 0.269 |
| queue_s | 12 | 0.021 | 0.021 | 0.024 | 0.024 | 0.024 |
| itl_ms | 1503 | 5.954 | 5.369 | 13.217 | 58.991 | 109.770 |
| tpot_ms | 12 | 5.778 | 5.874 | 6.547 | 6.664 | 6.693 |
| completion_s | 12 | 0.949 | 0.927 | 1.102 | 1.165 | 1.181 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.970

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 139.06 | 178.57 | 0.173 |
| 1 | struct | 3/3 | 395 | 135.96 | 173.41 | 0.172 |
| 2 | struct | 3/3 | 407 | 140.09 | 166.62 | 0.108 |
| 3 | struct | 3/3 | 402 | 138.37 | 174.09 | 0.105 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 310.95, "power_w_max": 427.64, "memory_used_mib_max": 20880.0, "util_pct_mean": 64.33333333333333, "energy_j_sampled": 870.2702750000001}}, "energy_j_sampled_total": 870.2702750000001, "j_per_completion_token": 0.5412128575870647, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
