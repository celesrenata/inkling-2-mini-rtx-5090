# cell 1x128Ki  mix=homog:coding  (1 agents x 131072 ctx = 131072 positions)
requests 2: ok 2, errors 0 {}, cancelled 0 {}
wall 8.05 s, aggregate completion 127.24 tok/s, tokens prompt 157098 cached 77824 completion 1024

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 2 | 2.601 | 2.601 | 4.801 | 4.996 | 5.045 |
| queue_s | 2 | 0.074 | 0.074 | 0.096 | 0.098 | 0.098 |
| itl_ms | 1005 | 2.827 | 0.058 | 8.121 | 11.487 | 114.355 |
| tpot_ms | 2 | 2.784 | 2.784 | 2.795 | 2.796 | 2.797 |
| completion_s | 2 | 4.023 | 4.023 | 6.229 | 6.425 | 6.474 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 1024 | 127.24 | 359.21 | 2.601 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 421.934, "power_w_max": 575.32, "memory_used_mib_max": 19724.0, "util_pct_mean": 68.2, "energy_j_sampled": 3730.8329800000006}}, "energy_j_sampled_total": 3730.8329800000006, "j_per_completion_token": 3.6433915820312506, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
