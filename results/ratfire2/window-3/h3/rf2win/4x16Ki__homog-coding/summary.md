# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.39 s, aggregate completion 495.72 tok/s, tokens prompt 118617 cached 65573 completion 5647

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.075 | 0.222 | 2.813 | 2.814 | 2.815 |
| queue_s | 12 | 0.053 | 0.051 | 0.081 | 0.082 | 0.082 |
| itl_ms | 5568 | 5.073 | 0.062 | 15.451 | 24.980 | 178.891 |
| tpot_ms | 12 | 5.011 | 5.311 | 6.434 | 6.722 | 6.794 |
| completion_s | 12 | 3.432 | 3.266 | 6.009 | 6.231 | 6.286 |

fairness (Jain): tok/s over wall 0.992, decode tok/s 0.998, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 134.84 | 187.12 | 0.201 |
| 1 | coding | 3/3 | 1263 | 110.87 | 202.32 | 0.240 |
| 2 | coding | 3/3 | 1536 | 134.84 | 200.51 | 0.213 |
| 3 | coding | 3/3 | 1312 | 115.17 | 210.38 | 0.231 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 449.6771428571429, "power_w_max": 570.14, "memory_used_mib_max": 18350.0, "util_pct_mean": 93.14285714285714, "energy_j_sampled": 5423.953855}}, "energy_j_sampled_total": 5423.953855, "j_per_completion_token": 0.9605018337170178, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
