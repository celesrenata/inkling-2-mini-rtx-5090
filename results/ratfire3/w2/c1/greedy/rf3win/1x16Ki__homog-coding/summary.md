# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.19 s, aggregate completion 365.26 tok/s, tokens prompt 29793 cached 16384 completion 1532

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.307 | 0.135 | 0.602 | 0.644 | 0.654 |
| queue_s | 3 | 0.028 | 0.025 | 0.034 | 0.035 | 0.035 |
| itl_ms | 1512 | 2.160 | 0.039 | 8.061 | 12.872 | 28.000 |
| tpot_ms | 3 | 2.140 | 2.183 | 2.304 | 2.315 | 2.318 |
| completion_s | 3 | 1.397 | 1.310 | 1.724 | 1.760 | 1.770 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 365.26 | 467.38 | 0.135 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 329.3966666666667, "power_w_max": 412.99, "memory_used_mib_max": 20824.0, "util_pct_mean": 82.33333333333333, "energy_j_sampled": 1448.64946}}, "energy_j_sampled_total": 1448.64946, "j_per_completion_token": 0.9455936422976502, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
