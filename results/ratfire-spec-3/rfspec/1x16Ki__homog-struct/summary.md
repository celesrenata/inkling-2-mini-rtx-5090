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
