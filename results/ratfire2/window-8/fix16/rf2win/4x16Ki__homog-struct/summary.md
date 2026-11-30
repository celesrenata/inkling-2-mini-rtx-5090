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
