# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 3.75 s, aggregate completion 349.83 tok/s, tokens prompt 29568 cached 16384 completion 1313

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.314 | 0.152 | 0.594 | 0.633 | 0.643 |
| queue_s | 3 | 0.030 | 0.029 | 0.033 | 0.033 | 0.033 |
| itl_ms | 1293 | 2.170 | 0.024 | 8.910 | 16.841 | 33.990 |
| tpot_ms | 3 | 2.198 | 2.319 | 2.485 | 2.499 | 2.503 |
| completion_s | 3 | 1.251 | 1.337 | 1.361 | 1.364 | 1.364 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1313 | 349.83 | 466.03 | 0.152 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 314.61333333333334, "power_w_max": 421.11, "memory_used_mib_max": 18938.0, "util_pct_mean": 59.333333333333336, "energy_j_sampled": 1262.2560549999998}}, "energy_j_sampled_total": 1262.2560549999998, "j_per_completion_token": 0.9613526694592535, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
