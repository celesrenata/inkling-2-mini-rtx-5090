# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.85 s, aggregate completion 315.69 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.318 | 0.210 | 0.566 | 0.597 | 0.605 |
| queue_s | 3 | 0.043 | 0.027 | 0.070 | 0.074 | 0.075 |
| itl_ms | 1512 | 2.570 | 0.042 | 11.540 | 21.729 | 50.708 |
| tpot_ms | 3 | 2.551 | 2.747 | 2.955 | 2.973 | 2.978 |
| completion_s | 3 | 1.617 | 1.720 | 1.980 | 2.003 | 2.009 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 315.69 | 392.23 | 0.210 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 412.395, "power_w_max": 447.32, "memory_used_mib_max": 19478.0, "util_pct_mean": 67.25, "energy_j_sampled": 2090.859345}}, "energy_j_sampled_total": 2090.859345, "j_per_completion_token": 1.3647906951697126, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.88 s, aggregate completion 237.43 tok/s, tokens prompt 1059 cached 135 completion 447

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.094 | 0.094 | 0.096 | 0.096 | 0.096 |
| queue_s | 3 | 0.016 | 0.015 | 0.020 | 0.020 | 0.021 |
| itl_ms | 417 | 3.769 | 3.763 | 10.132 | 26.920 | 44.157 |
| tpot_ms | 3 | 3.599 | 3.571 | 3.735 | 3.749 | 3.753 |
| completion_s | 3 | 0.627 | 0.617 | 0.680 | 0.686 | 0.687 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 447 | 237.43 | 277.59 | 0.094 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 440.315, "power_w_max": 449.59, "memory_used_mib_max": 19440.0, "util_pct_mean": 96.0, "energy_j_sampled": 837.919445}}, "energy_j_sampled_total": 837.919445, "j_per_completion_token": 1.8745401454138702, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.53 s, aggregate completion 668.55 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.248 | 0.202 | 3.340 | 3.343 | 3.343 |
| queue_s | 18 | 0.032 | 0.030 | 0.043 | 0.062 | 0.067 |
| itl_ms | 8911 | 6.300 | 3.914 | 17.815 | 47.914 | 220.209 |
| tpot_ms | 18 | 6.210 | 6.115 | 7.653 | 8.264 | 8.416 |
| completion_s | 18 | 4.367 | 3.715 | 7.250 | 7.560 | 7.637 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.996

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 113.25 | 171.03 | 0.193 |
| 1 | coding | 3/3 | 1448 | 107.04 | 149.30 | 0.201 |
| 2 | coding | 3/3 | 1456 | 107.63 | 154.84 | 0.192 |
| 3 | coding | 3/3 | 1536 | 113.54 | 171.35 | 0.278 |
| 4 | coding | 3/3 | 1536 | 113.54 | 156.52 | 0.197 |
| 5 | coding | 3/3 | 1536 | 113.54 | 163.06 | 0.237 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 425.8275, "power_w_max": 554.04, "memory_used_mib_max": 20340.0, "util_pct_mean": 82.375, "energy_j_sampled": 6074.547439999999}}, "energy_j_sampled_total": 6074.547439999999, "j_per_completion_token": 0.6716660150375939, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.50 s, aggregate completion 769.68 tok/s, tokens prompt 6380 cached 813 completion 2696

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.221 | 0.182 | 0.362 | 0.365 | 0.365 |
| queue_s | 18 | 0.022 | 0.022 | 0.027 | 0.027 | 0.027 |
| itl_ms | 2525 | 6.292 | 4.033 | 16.381 | 62.045 | 199.511 |
| tpot_ms | 18 | 5.968 | 6.177 | 7.095 | 7.215 | 7.245 |
| completion_s | 18 | 1.109 | 1.086 | 1.308 | 1.352 | 1.364 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.978

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 445 | 127.04 | 162.10 | 0.157 |
| 1 | struct | 3/3 | 471 | 134.47 | 163.33 | 0.167 |
| 2 | struct | 3/3 | 443 | 126.47 | 168.35 | 0.211 |
| 3 | struct | 3/3 | 462 | 131.90 | 184.57 | 0.211 |
| 4 | struct | 3/3 | 440 | 125.62 | 160.31 | 0.155 |
| 5 | struct | 3/3 | 435 | 124.19 | 168.30 | 0.116 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 314.4066666666667, "power_w_max": 439.1, "memory_used_mib_max": 19908.0, "util_pct_mean": 55.0, "energy_j_sampled": 1146.07726}}, "energy_j_sampled_total": 1146.07726, "j_per_completion_token": 0.42510284124629083, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
