# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.28 s, aggregate completion 314.89 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.076 | 0.074 | 0.080 | 0.080 | 0.080 |
| queue_s | 3 | 0.018 | 0.018 | 0.020 | 0.020 | 0.021 |
| itl_ms | 380 | 2.765 | 0.051 | 8.359 | 16.483 | 30.088 |
| tpot_ms | 3 | 2.621 | 2.525 | 2.831 | 2.858 | 2.865 |
| completion_s | 3 | 0.427 | 0.418 | 0.465 | 0.469 | 0.470 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 314.89 | 381.12 | 0.074 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 224.755, "power_w_max": 345.4, "memory_used_mib_max": 20680.0, "util_pct_mean": 80.5, "energy_j_sampled": 294.204295}}, "energy_j_sampled_total": 294.204295, "j_per_completion_token": 0.728228452970297, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
