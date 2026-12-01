# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.66 s, aggregate completion 266.00 tok/s, tokens prompt 1059 cached 135 completion 441

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.073 | 0.072 | 0.075 | 0.076 | 0.076 |
| queue_s | 3 | 0.019 | 0.018 | 0.023 | 0.024 | 0.024 |
| itl_ms | 411 | 3.481 | 0.033 | 7.358 | 14.924 | 641.634 |
| tpot_ms | 3 | 3.280 | 2.488 | 4.632 | 4.823 | 4.871 |
| completion_s | 3 | 0.552 | 0.456 | 0.758 | 0.785 | 0.792 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 441 | 266.00 | 304.42 | 0.072 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 272.24, "power_w_max": 328.01, "memory_used_mib_max": 21278.0, "util_pct_mean": 18.0, "energy_j_sampled": 457.63544}}, "energy_j_sampled_total": 457.63544, "j_per_completion_token": 1.0377220861678005, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
