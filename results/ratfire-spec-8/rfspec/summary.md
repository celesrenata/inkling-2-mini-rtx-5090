# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.09 s, aggregate completion 301.54 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.327 | 0.111 | 0.700 | 0.752 | 0.765 |
| queue_s | 3 | 0.032 | 0.033 | 0.034 | 0.034 | 0.034 |
| itl_ms | 1518 | 2.707 | 0.076 | 7.988 | 10.578 | 33.515 |
| tpot_ms | 3 | 2.681 | 2.625 | 2.787 | 2.801 | 2.805 |
| completion_s | 3 | 1.697 | 1.539 | 2.045 | 2.090 | 2.101 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 301.54 | 372.98 | 0.111 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 296.91999999999996, "power_w_max": 393.15, "memory_used_mib_max": 20812.0, "util_pct_mean": 48.0, "energy_j_sampled": 1600.82031}}, "energy_j_sampled_total": 1600.82031, "j_per_completion_token": 1.04220072265625, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.25 s, aggregate completion 322.91 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.076 | 0.073 | 0.080 | 0.080 | 0.081 |
| queue_s | 3 | 0.016 | 0.015 | 0.018 | 0.018 | 0.018 |
| itl_ms | 380 | 2.683 | 0.064 | 8.038 | 13.801 | 21.944 |
| tpot_ms | 3 | 2.550 | 2.520 | 2.650 | 2.662 | 2.665 |
| completion_s | 3 | 0.417 | 0.408 | 0.440 | 0.442 | 0.443 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 322.91 | 392.02 | 0.073 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 214.73499999999999, "power_w_max": 347.21, "memory_used_mib_max": 20664.0, "util_pct_mean": 25.0, "energy_j_sampled": 273.357655}}, "energy_j_sampled_total": 273.357655, "j_per_completion_token": 0.6766278589108912, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.00 s, aggregate completion 478.01 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.095 | 0.199 | 2.933 | 2.933 | 2.933 |
| queue_s | 12 | 0.050 | 0.045 | 0.075 | 0.076 | 0.076 |
| itl_ms | 5176 | 5.230 | 4.134 | 14.576 | 19.204 | 184.270 |
| tpot_ms | 12 | 5.205 | 5.255 | 6.197 | 6.311 | 6.340 |
| completion_s | 12 | 3.359 | 3.157 | 5.616 | 5.631 | 5.635 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 139.67 | 199.13 | 0.207 |
| 1 | coding | 3/3 | 1317 | 119.75 | 185.48 | 0.239 |
| 2 | coding | 3/3 | 1315 | 119.57 | 193.91 | 0.191 |
| 3 | coding | 3/3 | 1089 | 99.02 | 193.30 | 0.174 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 382.9142857142857, "power_w_max": 542.09, "memory_used_mib_max": 21524.0, "util_pct_mean": 78.57142857142857, "energy_j_sampled": 4586.272255000001}}, "energy_j_sampled_total": 4586.272255000001, "j_per_completion_token": 0.8724124510176908, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.74 s, aggregate completion 586.92 tok/s, tokens prompt 5170 cached 429 completion 1607

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.186 | 0.188 | 0.271 | 0.271 | 0.271 |
| queue_s | 12 | 0.023 | 0.023 | 0.027 | 0.027 | 0.027 |
| itl_ms | 1502 | 5.560 | 4.352 | 13.222 | 58.071 | 172.724 |
| tpot_ms | 12 | 5.317 | 5.209 | 6.185 | 6.221 | 6.230 |
| completion_s | 12 | 0.893 | 0.889 | 1.034 | 1.121 | 1.143 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.951

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 147.55 | 197.99 | 0.207 |
| 1 | struct | 3/3 | 394 | 143.90 | 193.86 | 0.207 |
| 2 | struct | 3/3 | 407 | 148.65 | 179.33 | 0.108 |
| 3 | struct | 3/3 | 402 | 146.82 | 181.97 | 0.108 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 296.7366666666667, "power_w_max": 411.0, "memory_used_mib_max": 20990.0, "util_pct_mean": 66.33333333333333, "energy_j_sampled": 754.9909}}, "energy_j_sampled_total": 754.9909, "j_per_completion_token": 0.4698138767890479, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
