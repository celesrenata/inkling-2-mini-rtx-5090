# cell 1x128Ki  mix=homog:coding  (1 agents x 131072 ctx = 131072 positions)
requests 2: ok 2, errors 0 {}, cancelled 0 {}
wall 8.07 s, aggregate completion 126.95 tok/s, tokens prompt 157098 cached 77824 completion 1024

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 2 | 2.592 | 2.592 | 4.744 | 4.935 | 4.983 |
| queue_s | 2 | 0.073 | 0.073 | 0.091 | 0.092 | 0.093 |
| itl_ms | 1005 | 2.867 | 0.051 | 8.245 | 14.111 | 111.771 |
| tpot_ms | 2 | 2.819 | 2.819 | 2.850 | 2.853 | 2.853 |
| completion_s | 2 | 4.033 | 4.033 | 6.200 | 6.393 | 6.441 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 1024 | 126.95 | 354.68 | 2.592 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 411.90599999999995, "power_w_max": 565.27, "memory_used_mib_max": 19888.0, "util_pct_mean": 74.0, "energy_j_sampled": 3637.51524}}, "energy_j_sampled_total": 3637.51524, "j_per_completion_token": 3.5522609765625, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
