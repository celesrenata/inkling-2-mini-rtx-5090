# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 7.99 s, aggregate completion 354.48 tok/s, tokens prompt 79259 cached 0 completion 2833

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 4.720 | 4.721 | 4.725 | 4.725 | 4.726 |
| queue_s | 6 | 0.058 | 0.067 | 0.070 | 0.070 | 0.070 |
| itl_ms | 2791 | 6.017 | 4.352 | 17.971 | 21.896 | 132.564 |
| tpot_ms | 6 | 5.913 | 5.904 | 6.318 | 6.380 | 6.396 |
| completion_s | 6 | 7.522 | 7.740 | 7.949 | 7.981 | 7.989 |

fairness (Jain): tok/s over wall 0.966, decode tok/s 0.998, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 64.06 | 176.04 | 4.709 |
| 1 | coding | 1/1 | 273 | 34.16 | 181.61 | 4.726 |
| 2 | coding | 1/1 | 512 | 64.06 | 173.98 | 4.725 |
| 3 | coding | 1/1 | 512 | 64.06 | 164.99 | 4.721 |
| 4 | coding | 1/1 | 512 | 64.06 | 156.35 | 4.721 |
| 5 | coding | 1/1 | 512 | 64.06 | 164.31 | 4.720 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 454.312, "power_w_max": 548.96, "memory_used_mib_max": 22822.0, "util_pct_mean": 77.2, "energy_j_sampled": 3822.9693449999995}}, "energy_j_sampled_total": 3822.9693449999995, "j_per_completion_token": 1.3494420561242497, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 5, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
