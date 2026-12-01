# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.46 s, aggregate completion 304.01 tok/s, tokens prompt 1059 cached 135 completion 444

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.076 | 0.077 | 0.077 | 0.077 | 0.077 |
| queue_s | 3 | 0.020 | 0.021 | 0.022 | 0.022 | 0.022 |
| itl_ms | 414 | 2.937 | 0.067 | 9.986 | 18.056 | 28.253 |
| tpot_ms | 3 | 2.796 | 2.832 | 2.923 | 2.932 | 2.934 |
| completion_s | 3 | 0.486 | 0.483 | 0.500 | 0.501 | 0.502 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 444 | 304.01 | 358.50 | 0.077 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 218.21, "power_w_max": 341.17, "memory_used_mib_max": 20958.0, "util_pct_mean": 33.5, "energy_j_sampled": 323.82364}}, "energy_j_sampled_total": 323.82364, "j_per_completion_token": 0.7293325225225226, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
