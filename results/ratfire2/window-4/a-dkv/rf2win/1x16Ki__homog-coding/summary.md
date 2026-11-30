# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.40 s, aggregate completion 348.84 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.278 | 0.133 | 0.526 | 0.560 | 0.569 |
| queue_s | 3 | 0.027 | 0.026 | 0.030 | 0.031 | 0.031 |
| itl_ms | 1515 | 2.355 | 0.052 | 8.094 | 12.736 | 23.847 |
| tpot_ms | 3 | 2.328 | 2.176 | 2.803 | 2.859 | 2.873 |
| completion_s | 3 | 1.467 | 1.244 | 1.958 | 2.021 | 2.037 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 348.84 | 429.61 | 0.133 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 287.9525, "power_w_max": 417.77, "memory_used_mib_max": 18928.0, "util_pct_mean": 54.25, "energy_j_sampled": 1789.0205349999999}}, "energy_j_sampled_total": 1789.0205349999999, "j_per_completion_token": 1.1647269108072915, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
