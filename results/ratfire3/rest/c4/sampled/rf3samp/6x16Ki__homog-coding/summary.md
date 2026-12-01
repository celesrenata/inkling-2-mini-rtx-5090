# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 7.80 s, aggregate completion 393.81 tok/s, tokens prompt 79259 cached 0 completion 3072

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 4.526 | 4.528 | 4.530 | 4.530 | 4.530 |
| queue_s | 6 | 0.068 | 0.074 | 0.076 | 0.076 | 0.076 |
| itl_ms | 3030 | 6.001 | 4.468 | 17.313 | 21.130 | 129.570 |
| tpot_ms | 6 | 5.931 | 5.932 | 6.337 | 6.387 | 6.400 |
| completion_s | 6 | 7.556 | 7.560 | 7.766 | 7.792 | 7.798 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 65.64 | 169.54 | 4.530 |
| 1 | coding | 1/1 | 512 | 65.64 | 181.84 | 4.513 |
| 2 | coding | 1/1 | 512 | 65.64 | 176.35 | 4.529 |
| 3 | coding | 1/1 | 512 | 65.64 | 162.60 | 4.527 |
| 4 | coding | 1/1 | 512 | 65.64 | 156.26 | 4.528 |
| 5 | coding | 1/1 | 512 | 65.64 | 167.64 | 4.526 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 471.85599999999994, "power_w_max": 569.63, "memory_used_mib_max": 20786.0, "util_pct_mean": 60.6, "energy_j_sampled": 3919.86776}}, "energy_j_sampled_total": 3919.86776, "j_per_completion_token": 1.2759986197916666, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 6, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
