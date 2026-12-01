# cell 6x16Ki  mix=homog:struct  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 3.93 s, aggregate completion 685.39 tok/s, tokens prompt 6380 cached 813 completion 2693

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 0.226 | 0.203 | 0.360 | 0.361 | 0.361 |
| queue_s | 18 | 0.023 | 0.022 | 0.029 | 0.030 | 0.031 |
| itl_ms | 2522 | 6.808 | 4.129 | 16.466 | 65.860 | 402.619 |
| tpot_ms | 18 | 6.514 | 6.727 | 8.026 | 8.109 | 8.130 |
| completion_s | 18 | 1.195 | 1.181 | 1.396 | 1.423 | 1.429 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.990, prefill tok/s 0.980

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 444 | 113.00 | 141.95 | 0.184 |
| 1 | struct | 3/3 | 465 | 118.35 | 138.38 | 0.114 |
| 2 | struct | 3/3 | 443 | 112.75 | 177.00 | 0.218 |
| 3 | struct | 3/3 | 466 | 118.60 | 157.79 | 0.203 |
| 4 | struct | 3/3 | 440 | 111.98 | 142.02 | 0.173 |
| 5 | struct | 3/3 | 435 | 110.71 | 172.89 | 0.218 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 318.75333333333333, "power_w_max": 455.82, "memory_used_mib_max": 19888.0, "util_pct_mean": 78.0, "energy_j_sampled": 1317.25174}}, "energy_j_sampled_total": 1317.25174, "j_per_completion_token": 0.4891391533605644, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
