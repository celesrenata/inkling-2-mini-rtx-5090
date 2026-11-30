# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.25 s, aggregate completion 322.91 tok/s, tokens prompt 1310 cached 108 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.076 | 0.073 | 0.080 | 0.080 | 0.081 |
| queue_s | 3 | 0.016 | 0.015 | 0.018 | 0.018 | 0.018 |
| itl_ms | 380 | 2.683 | 0.064 | 8.038 | 13.801 | 21.944 |
| tpot_ms | 3 | 2.550 | 2.520 | 2.650 | 2.662 | 2.665 |
| completion_s | 3 | 0.417 | 0.408 | 0.440 | 0.442 | 0.443 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 322.91 | 392.02 | 0.073 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 214.73499999999999, "power_w_max": 347.21, "memory_used_mib_max": 20664.0, "util_pct_mean": 25.0, "energy_j_sampled": 273.357655}}, "energy_j_sampled_total": 273.357655, "j_per_completion_token": 0.6766278589108912, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
