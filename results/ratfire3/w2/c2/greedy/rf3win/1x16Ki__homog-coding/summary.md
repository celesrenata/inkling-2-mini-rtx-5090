# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.35 s, aggregate completion 352.37 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.297 | 0.159 | 0.557 | 0.593 | 0.601 |
| queue_s | 3 | 0.025 | 0.025 | 0.027 | 0.027 | 0.027 |
| itl_ms | 1512 | 2.282 | 0.044 | 8.104 | 13.954 | 31.923 |
| tpot_ms | 3 | 2.259 | 2.413 | 2.558 | 2.571 | 2.574 |
| completion_s | 3 | 1.448 | 1.382 | 1.863 | 1.906 | 1.917 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 352.37 | 442.67 | 0.159 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 329.4866666666667, "power_w_max": 428.54, "memory_used_mib_max": 21430.0, "util_pct_mean": 86.33333333333333, "energy_j_sampled": 1493.7248350000002}}, "energy_j_sampled_total": 1493.7248350000002, "j_per_completion_token": 0.9750162108355093, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
