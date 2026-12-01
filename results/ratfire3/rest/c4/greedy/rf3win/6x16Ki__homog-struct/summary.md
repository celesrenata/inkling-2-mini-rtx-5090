# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.50 s, aggregate completion 769.68 tok/s, tokens prompt 6380 cached 813 completion 2696

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.221 | 0.182 | 0.362 | 0.365 | 0.365 |
| queue_s | 18 | 0.022 | 0.022 | 0.027 | 0.027 | 0.027 |
| itl_ms | 2525 | 6.292 | 4.033 | 16.381 | 62.045 | 199.511 |
| tpot_ms | 18 | 5.968 | 6.177 | 7.095 | 7.215 | 7.245 |
| completion_s | 18 | 1.109 | 1.086 | 1.308 | 1.352 | 1.364 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.978

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 445 | 127.04 | 162.10 | 0.157 |
| 1 | struct | 3/3 | 471 | 134.47 | 163.33 | 0.167 |
| 2 | struct | 3/3 | 443 | 126.47 | 168.35 | 0.211 |
| 3 | struct | 3/3 | 462 | 131.90 | 184.57 | 0.211 |
| 4 | struct | 3/3 | 440 | 125.62 | 160.31 | 0.155 |
| 5 | struct | 3/3 | 435 | 124.19 | 168.30 | 0.116 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 314.4066666666667, "power_w_max": 439.1, "memory_used_mib_max": 19908.0, "util_pct_mean": 55.0, "energy_j_sampled": 1146.07726}}, "energy_j_sampled_total": 1146.07726, "j_per_completion_token": 0.42510284124629083, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
