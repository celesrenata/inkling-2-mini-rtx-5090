# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.61 s, aggregate completion 333.31 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.284 | 0.134 | 0.539 | 0.575 | 0.584 |
| queue_s | 3 | 0.030 | 0.032 | 0.033 | 0.033 | 0.033 |
| itl_ms | 1511 | 2.485 | 0.043 | 7.978 | 12.115 | 205.272 |
| tpot_ms | 3 | 2.449 | 2.572 | 2.719 | 2.732 | 2.735 |
| completion_s | 3 | 1.535 | 1.447 | 1.928 | 1.971 | 1.982 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 333.31 | 408.29 | 0.134 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 427.6475, "power_w_max": 442.57, "memory_used_mib_max": 21038.0, "util_pct_mean": 98.0, "energy_j_sampled": 1964.7737699999998}}, "energy_j_sampled_total": 1964.7737699999998, "j_per_completion_token": 1.27914958984375, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.31 s, aggregate completion 321.86 tok/s, tokens prompt 971 cached 111 completion 421

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.071 | 0.070 | 0.072 | 0.072 | 0.072 |
| queue_s | 3 | 0.017 | 0.017 | 0.020 | 0.020 | 0.020 |
| itl_ms | 391 | 2.729 | 0.108 | 8.014 | 14.649 | 16.519 |
| tpot_ms | 3 | 2.618 | 2.608 | 2.702 | 2.710 | 2.712 |
| completion_s | 3 | 0.436 | 0.427 | 0.452 | 0.454 | 0.455 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 421 | 321.86 | 381.88 | 0.070 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 237.32000000000002, "power_w_max": 397.72, "memory_used_mib_max": 20962.0, "util_pct_mean": 50.5, "energy_j_sampled": 315.63560000000007}}, "energy_j_sampled_total": 315.63560000000007, "j_per_completion_token": 0.7497282660332543, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.58 s, aggregate completion 578.18 tok/s, tokens prompt 118617 cached 65573 completion 6116

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.873 | 0.208 | 2.228 | 2.229 | 2.229 |
| queue_s | 12 | 0.042 | 0.037 | 0.070 | 0.076 | 0.077 |
| itl_ms | 6033 | 5.071 | 3.813 | 14.334 | 27.642 | 119.821 |
| tpot_ms | 12 | 5.019 | 4.958 | 6.310 | 6.343 | 6.352 |
| completion_s | 12 | 3.423 | 2.963 | 5.028 | 5.386 | 5.475 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 145.21 | 197.58 | 0.191 |
| 1 | coding | 3/3 | 1508 | 142.56 | 188.82 | 0.212 |
| 2 | coding | 3/3 | 1536 | 145.21 | 202.54 | 0.203 |
| 3 | coding | 3/3 | 1536 | 145.21 | 209.86 | 0.279 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 405.925, "power_w_max": 563.72, "memory_used_mib_max": 21420.0, "util_pct_mean": 72.33333333333333, "energy_j_sampled": 4676.754760000001}}, "energy_j_sampled_total": 4676.754760000001, "j_per_completion_token": 0.7646754022236757, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.58 s, aggregate completion 637.99 tok/s, tokens prompt 3866 cached 426 completion 1647

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.165 | 0.155 | 0.237 | 0.237 | 0.237 |
| queue_s | 12 | 0.020 | 0.020 | 0.024 | 0.024 | 0.024 |
| itl_ms | 1527 | 5.127 | 3.001 | 14.216 | 57.298 | 120.030 |
| tpot_ms | 12 | 4.825 | 4.723 | 5.756 | 6.017 | 6.083 |
| completion_s | 12 | 0.823 | 0.804 | 0.967 | 0.978 | 0.981 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 1.000, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 424 | 164.24 | 202.26 | 0.151 |
| 1 | struct | 3/3 | 419 | 162.31 | 203.56 | 0.172 |
| 2 | struct | 3/3 | 400 | 154.95 | 213.12 | 0.126 |
| 3 | struct | 3/3 | 404 | 156.50 | 209.77 | 0.160 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 326.0133333333334, "power_w_max": 441.54, "memory_used_mib_max": 21102.0, "util_pct_mean": 82.0, "energy_j_sampled": 783.51746}}, "energy_j_sampled_total": 783.51746, "j_per_completion_token": 0.47572401942926534, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
