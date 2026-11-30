# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.26 s, aggregate completion 320.95 tok/s, tokens prompt 971 cached 111 completion 405

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.073 | 0.072 | 0.076 | 0.077 | 0.077 |
| queue_s | 3 | 0.019 | 0.019 | 0.021 | 0.022 | 0.022 |
| itl_ms | 375 | 2.732 | 0.060 | 8.488 | 13.904 | 22.317 |
| tpot_ms | 3 | 2.596 | 2.612 | 2.633 | 2.634 | 2.635 |
| completion_s | 3 | 0.420 | 0.430 | 0.444 | 0.445 | 0.445 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 405 | 320.95 | 385.44 | 0.072 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 226.315, "power_w_max": 376.8, "memory_used_mib_max": 18856.0, "util_pct_mean": 28.5, "energy_j_sampled": 291.04109}}, "energy_j_sampled_total": 291.04109, "j_per_completion_token": 0.718619975308642, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
