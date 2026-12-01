# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.74 s, aggregate completion 613.38 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.360 | 0.275 | 3.588 | 3.589 | 3.589 |
| queue_s | 18 | 0.036 | 0.029 | 0.067 | 0.069 | 0.069 |
| itl_ms | 8911 | 6.898 | 3.781 | 20.251 | 59.371 | 277.496 |
| tpot_ms | 18 | 6.803 | 7.133 | 8.652 | 9.255 | 9.405 |
| completion_s | 18 | 4.776 | 4.292 | 7.397 | 7.830 | 7.939 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.995

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 103.90 | 152.89 | 0.228 |
| 1 | coding | 3/3 | 1448 | 98.21 | 135.92 | 0.224 |
| 2 | coding | 3/3 | 1456 | 98.75 | 144.37 | 0.312 |
| 3 | coding | 3/3 | 1536 | 104.17 | 155.25 | 0.291 |
| 4 | coding | 3/3 | 1536 | 104.17 | 143.68 | 0.260 |
| 5 | coding | 3/3 | 1536 | 104.17 | 149.48 | 0.385 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 407.02125, "power_w_max": 522.33, "memory_used_mib_max": 22280.0, "util_pct_mean": 79.0, "energy_j_sampled": 6313.44266}}, "energy_j_sampled_total": 6313.44266, "j_per_completion_token": 0.6980807894736841, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
