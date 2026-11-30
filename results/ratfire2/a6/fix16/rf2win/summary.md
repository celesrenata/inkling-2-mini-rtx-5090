# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.39 s, aggregate completion 591.60 tok/s, tokens prompt 118617 cached 65536 completion 6144

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.867 | 0.189 | 2.239 | 2.239 | 2.239 |
| queue_s | 12 | 0.035 | 0.034 | 0.052 | 0.063 | 0.065 |
| itl_ms | 6052 | 4.896 | 1.078 | 14.779 | 19.398 | 147.918 |
| tpot_ms | 12 | 4.833 | 4.995 | 5.935 | 6.050 | 6.079 |
| completion_s | 12 | 3.337 | 3.017 | 5.049 | 5.286 | 5.345 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 147.90 | 200.48 | 0.174 |
| 1 | coding | 3/3 | 1536 | 147.90 | 196.57 | 0.173 |
| 2 | coding | 3/3 | 1536 | 147.90 | 210.21 | 0.217 |
| 3 | coding | 3/3 | 1536 | 147.90 | 222.27 | 0.192 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 404.02500000000003, "power_w_max": 548.65, "memory_used_mib_max": 19950.0, "util_pct_mean": 91.5, "energy_j_sampled": 4479.419645000001}}, "energy_j_sampled_total": 4479.419645000001, "j_per_completion_token": 0.7290722078450522, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.44 s, aggregate completion 662.13 tok/s, tokens prompt 3866 cached 426 completion 1618

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.165 | 0.168 | 0.235 | 0.235 | 0.235 |
| queue_s | 12 | 0.021 | 0.020 | 0.025 | 0.025 | 0.026 |
| itl_ms | 1510 | 4.865 | 2.731 | 13.222 | 55.917 | 110.551 |
| tpot_ms | 12 | 4.606 | 4.818 | 5.407 | 5.422 | 5.425 |
| completion_s | 12 | 0.783 | 0.760 | 0.937 | 0.953 | 0.957 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 165.33 | 210.92 | 0.115 |
| 1 | struct | 3/3 | 418 | 171.06 | 216.77 | 0.189 |
| 2 | struct | 3/3 | 400 | 163.69 | 230.50 | 0.189 |
| 3 | struct | 3/3 | 396 | 162.05 | 209.69 | 0.146 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 293.19, "power_w_max": 419.71, "memory_used_mib_max": 19616.0, "util_pct_mean": 41.0, "energy_j_sampled": 650.5329399999999}}, "energy_j_sampled_total": 650.5329399999999, "j_per_completion_token": 0.40205991347342396, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.48 s, aggregate completion 683.80 tok/s, tokens prompt 178083 cached 98446 completion 9216

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.200 | 0.211 | 3.196 | 3.197 | 3.197 |
| queue_s | 18 | 0.038 | 0.029 | 0.070 | 0.071 | 0.071 |
| itl_ms | 9087 | 6.239 | 3.993 | 17.572 | 38.835 | 323.500 |
| tpot_ms | 18 | 6.168 | 6.192 | 7.839 | 8.113 | 8.182 |
| completion_s | 18 | 4.352 | 3.968 | 6.697 | 7.077 | 7.172 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 113.97 | 156.40 | 0.222 |
| 1 | coding | 3/3 | 1536 | 113.97 | 156.47 | 0.286 |
| 2 | coding | 3/3 | 1536 | 113.97 | 160.89 | 0.239 |
| 3 | coding | 3/3 | 1536 | 113.97 | 171.34 | 0.194 |
| 4 | coding | 3/3 | 1536 | 113.97 | 167.11 | 0.190 |
| 5 | coding | 3/3 | 1536 | 113.97 | 161.69 | 0.199 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 413.58875, "power_w_max": 556.62, "memory_used_mib_max": 20502.0, "util_pct_mean": 80.125, "energy_j_sampled": 5910.638695}}, "energy_j_sampled_total": 5910.638695, "j_per_completion_token": 0.6413453445095486, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.12 s, aggregate completion 768.72 tok/s, tokens prompt 5800 cached 642 completion 2399

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.329 | 0.308 | 0.786 | 0.805 | 0.810 |
| queue_s | 18 | 0.022 | 0.021 | 0.028 | 0.028 | 0.028 |
| itl_ms | 2243 | 5.492 | 0.018 | 13.669 | 59.254 | 688.764 |
| tpot_ms | 18 | 5.213 | 5.141 | 7.632 | 8.805 | 9.098 |
| completion_s | 18 | 1.019 | 0.995 | 1.279 | 1.302 | 1.307 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.984, prefill tok/s 0.953

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 129.46 | 240.02 | 0.358 |
| 1 | struct | 3/3 | 417 | 133.62 | 175.62 | 0.232 |
| 2 | struct | 3/3 | 401 | 128.49 | 174.12 | 0.255 |
| 3 | struct | 3/3 | 396 | 126.89 | 178.86 | 0.307 |
| 4 | struct | 3/3 | 388 | 124.33 | 181.88 | 0.308 |
| 5 | struct | 3/3 | 393 | 125.93 | 218.36 | 0.354 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 307.64, "power_w_max": 427.09, "memory_used_mib_max": 20038.0, "util_pct_mean": 55.666666666666664, "energy_j_sampled": 950.350525}}, "energy_j_sampled_total": 950.350525, "j_per_completion_token": 0.3961444456023343, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
