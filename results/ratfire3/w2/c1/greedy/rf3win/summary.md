# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.19 s, aggregate completion 365.26 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.307 | 0.135 | 0.602 | 0.644 | 0.654 |
| queue_s | 3 | 0.028 | 0.025 | 0.034 | 0.035 | 0.035 |
| itl_ms | 1512 | 2.160 | 0.039 | 8.061 | 12.872 | 28.000 |
| tpot_ms | 3 | 2.140 | 2.183 | 2.304 | 2.315 | 2.318 |
| completion_s | 3 | 1.397 | 1.310 | 1.724 | 1.760 | 1.770 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 365.26 | 467.38 | 0.135 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 329.3966666666667, "power_w_max": 412.99, "memory_used_mib_max": 20824.0, "util_pct_mean": 82.33333333333333, "energy_j_sampled": 1448.64946}}, "energy_j_sampled_total": 1448.64946, "j_per_completion_token": 0.9455936422976502, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.46 s, aggregate completion 304.01 tok/s, tokens prompt 1059 cached 135 completion 444

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.076 | 0.077 | 0.077 | 0.077 | 0.077 |
| queue_s | 3 | 0.020 | 0.021 | 0.022 | 0.022 | 0.022 |
| itl_ms | 414 | 2.937 | 0.067 | 9.986 | 18.056 | 28.253 |
| tpot_ms | 3 | 2.796 | 2.832 | 2.923 | 2.932 | 2.934 |
| completion_s | 3 | 0.486 | 0.483 | 0.500 | 0.501 | 0.502 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 444 | 304.01 | 358.50 | 0.077 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 218.21, "power_w_max": 341.17, "memory_used_mib_max": 20958.0, "util_pct_mean": 33.5, "energy_j_sampled": 323.82364}}, "energy_j_sampled_total": 323.82364, "j_per_completion_token": 0.7293325225225226, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.21 s, aggregate completion 636.44 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.337 | 0.305 | 3.526 | 3.548 | 3.553 |
| queue_s | 18 | 0.039 | 0.033 | 0.069 | 0.070 | 0.071 |
| itl_ms | 8911 | 6.526 | 3.743 | 19.036 | 44.837 | 178.207 |
| tpot_ms | 18 | 6.433 | 6.512 | 7.949 | 8.787 | 8.997 |
| completion_s | 18 | 4.570 | 3.863 | 7.581 | 8.005 | 8.111 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.989

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 107.81 | 162.06 | 0.337 |
| 1 | coding | 3/3 | 1448 | 101.90 | 145.96 | 0.337 |
| 2 | coding | 3/3 | 1456 | 102.46 | 153.66 | 0.340 |
| 3 | coding | 3/3 | 1536 | 108.09 | 164.48 | 0.203 |
| 4 | coding | 3/3 | 1536 | 108.09 | 150.14 | 0.273 |
| 5 | coding | 3/3 | 1536 | 108.09 | 155.41 | 0.217 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 392.94124999999997, "power_w_max": 518.11, "memory_used_mib_max": 22262.0, "util_pct_mean": 78.375, "energy_j_sampled": 5952.6572400000005}}, "energy_j_sampled_total": 5952.6572400000005, "j_per_completion_token": 0.6581885493144627, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.63 s, aggregate completion 743.10 tok/s, tokens prompt 6380 cached 813 completion 2697

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.249 | 0.257 | 0.372 | 0.372 | 0.372 |
| queue_s | 18 | 0.022 | 0.021 | 0.029 | 0.029 | 0.029 |
| itl_ms | 2526 | 6.293 | 4.026 | 16.162 | 63.619 | 262.028 |
| tpot_ms | 18 | 6.010 | 6.059 | 7.368 | 7.774 | 7.875 |
| completion_s | 18 | 1.144 | 1.126 | 1.375 | 1.469 | 1.493 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.997, prefill tok/s 0.942

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 443 | 122.06 | 161.41 | 0.257 |
| 1 | struct | 3/3 | 462 | 127.29 | 151.49 | 0.116 |
| 2 | struct | 3/3 | 443 | 122.06 | 169.05 | 0.146 |
| 3 | struct | 3/3 | 464 | 127.84 | 180.59 | 0.263 |
| 4 | struct | 3/3 | 440 | 121.23 | 164.35 | 0.241 |
| 5 | struct | 3/3 | 445 | 122.61 | 173.76 | 0.262 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 304.90333333333336, "power_w_max": 415.35, "memory_used_mib_max": 21730.0, "util_pct_mean": 72.66666666666667, "energy_j_sampled": 1153.02961}}, "energy_j_sampled_total": 1153.02961, "j_per_completion_token": 0.42752302929180575, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
