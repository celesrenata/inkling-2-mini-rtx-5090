# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.32 s, aggregate completion 335.33 tok/s, tokens prompt 1059 cached 135 completion 444

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.071 | 0.070 | 0.074 | 0.075 | 0.075 |
| queue_s | 3 | 0.018 | 0.017 | 0.022 | 0.023 | 0.023 |
| itl_ms | 414 | 2.678 | 0.063 | 8.074 | 16.166 | 20.043 |
| tpot_ms | 3 | 2.513 | 2.437 | 2.648 | 2.667 | 2.672 |
| completion_s | 3 | 0.441 | 0.446 | 0.473 | 0.475 | 0.476 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 444 | 335.33 | 397.77 | 0.070 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 208.70999999999998, "power_w_max": 348.34, "memory_used_mib_max": 19356.0, "util_pct_mean": 3.0, "energy_j_sampled": 280.50624}}, "energy_j_sampled_total": 280.50624, "j_per_completion_token": 0.6317708108108108, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
