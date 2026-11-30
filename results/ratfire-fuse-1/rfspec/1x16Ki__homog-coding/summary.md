# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.22 s, aggregate completion 294.34 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.343 | 0.114 | 0.736 | 0.791 | 0.805 |
| queue_s | 3 | 0.045 | 0.035 | 0.065 | 0.067 | 0.068 |
| itl_ms | 1518 | 2.754 | 0.071 | 8.057 | 12.605 | 28.313 |
| tpot_ms | 3 | 2.731 | 2.720 | 2.852 | 2.863 | 2.866 |
| completion_s | 3 | 1.739 | 1.575 | 2.081 | 2.126 | 2.137 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 294.34 | 366.14 | 0.114 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 321.4575, "power_w_max": 406.48, "memory_used_mib_max": 20826.0, "util_pct_mean": 81.0, "energy_j_sampled": 1743.4223299999994}}, "energy_j_sampled_total": 1743.4223299999994, "j_per_completion_token": 1.135040579427083, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
