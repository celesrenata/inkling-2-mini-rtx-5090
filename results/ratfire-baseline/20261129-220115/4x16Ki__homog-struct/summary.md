# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.86 s, aggregate completion 568.57 tok/s, tokens prompt 5173 cached 318 completion 1625

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.177 | 0.122 | 0.275 | 0.276 | 0.276 |
| queue_s | 12 | 0.021 | 0.022 | 0.024 | 0.024 | 0.024 |
| itl_ms | 1517 | 5.838 | 4.341 | 13.700 | 67.220 | 108.239 |
| tpot_ms | 12 | 5.568 | 5.749 | 6.523 | 6.579 | 6.593 |
| completion_s | 12 | 0.926 | 0.917 | 1.136 | 1.182 | 1.193 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 1.000, prefill tok/s 0.996

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 407 | 142.40 | 182.46 | 0.122 |
| 1 | struct | 3/3 | 417 | 145.90 | 177.05 | 0.122 |
| 2 | struct | 3/3 | 385 | 134.71 | 176.65 | 0.190 |
| 3 | struct | 3/3 | 416 | 145.55 | 181.97 | 0.121 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 325.43333333333334, "power_w_max": 446.73, "memory_used_mib_max": 21232.0, "util_pct_mean": 73.66666666666667, "energy_j_sampled": 899.545515}}, "energy_j_sampled_total": 899.545515, "j_per_completion_token": 0.5535664707692308, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
