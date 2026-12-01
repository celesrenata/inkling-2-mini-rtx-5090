# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.21 s, aggregate completion 636.44 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.337 | 0.305 | 3.526 | 3.548 | 3.553 |
| queue_s | 18 | 0.039 | 0.033 | 0.069 | 0.070 | 0.071 |
| itl_ms | 8911 | 6.526 | 3.743 | 19.036 | 44.837 | 178.207 |
| tpot_ms | 18 | 6.433 | 6.512 | 7.949 | 8.787 | 8.997 |
| completion_s | 18 | 4.570 | 3.863 | 7.581 | 8.005 | 8.111 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.989

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 107.81 | 162.06 | 0.337 |
| 1 | coding | 3/3 | 1448 | 101.90 | 145.96 | 0.337 |
| 2 | coding | 3/3 | 1456 | 102.46 | 153.66 | 0.340 |
| 3 | coding | 3/3 | 1536 | 108.09 | 164.48 | 0.203 |
| 4 | coding | 3/3 | 1536 | 108.09 | 150.14 | 0.273 |
| 5 | coding | 3/3 | 1536 | 108.09 | 155.41 | 0.217 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 392.94124999999997, "power_w_max": 518.11, "memory_used_mib_max": 22262.0, "util_pct_mean": 78.375, "energy_j_sampled": 5952.6572400000005}}, "energy_j_sampled_total": 5952.6572400000005, "j_per_completion_token": 0.6581885493144627, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
