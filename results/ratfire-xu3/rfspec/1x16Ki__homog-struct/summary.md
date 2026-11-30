# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.23 s, aggregate completion 327.73 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.075 | 0.074 | 0.078 | 0.079 | 0.079 |
| queue_s | 3 | 0.020 | 0.020 | 0.022 | 0.023 | 0.023 |
| itl_ms | 380 | 2.644 | 0.056 | 8.084 | 17.689 | 24.055 |
| tpot_ms | 3 | 2.512 | 2.496 | 2.556 | 2.561 | 2.562 |
| completion_s | 3 | 0.411 | 0.409 | 0.425 | 0.427 | 0.427 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 327.73 | 398.06 | 0.074 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 236.89999999999998, "power_w_max": 394.95, "memory_used_mib_max": 20688.0, "util_pct_mean": 57.0, "energy_j_sampled": 296.8357}}, "energy_j_sampled_total": 296.8357, "j_per_completion_token": 0.7347418316831682, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
