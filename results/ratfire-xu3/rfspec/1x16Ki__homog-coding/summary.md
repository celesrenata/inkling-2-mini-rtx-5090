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
