# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.24 s, aggregate completion 334.30 tok/s, tokens prompt 971 cached 111 completion 414

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.078 | 0.078 | 0.083 | 0.084 | 0.084 |
| queue_s | 3 | 0.021 | 0.023 | 0.024 | 0.024 | 0.024 |
| itl_ms | 387 | 2.563 | 0.047 | 8.544 | 16.393 | 31.945 |
| tpot_ms | 3 | 2.442 | 2.481 | 2.522 | 2.525 | 2.526 |
| completion_s | 3 | 0.412 | 0.411 | 0.420 | 0.421 | 0.421 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 414 | 334.30 | 410.18 | 0.078 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 230.85, "power_w_max": 359.83, "memory_used_mib_max": 18104.0, "util_pct_mean": 59.0, "energy_j_sampled": 290.64014999999995}}, "energy_j_sampled_total": 290.64014999999995, "j_per_completion_token": 0.7020293478260868, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
