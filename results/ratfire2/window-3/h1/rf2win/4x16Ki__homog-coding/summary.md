# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.86 s, aggregate completion 543.70 tok/s, tokens prompt 118617 cached 65573 completion 5905

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.958 | 0.194 | 2.484 | 2.485 | 2.485 |
| queue_s | 12 | 0.039 | 0.034 | 0.071 | 0.073 | 0.073 |
| itl_ms | 5820 | 4.718 | 0.074 | 14.048 | 20.541 | 194.543 |
| tpot_ms | 12 | 4.651 | 4.621 | 6.086 | 6.386 | 6.461 |
| completion_s | 12 | 3.248 | 2.887 | 5.165 | 5.381 | 5.434 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.995, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1313 | 120.89 | 223.99 | 0.192 |
| 1 | coding | 3/3 | 1520 | 139.95 | 210.79 | 0.195 |
| 2 | coding | 3/3 | 1536 | 141.43 | 235.87 | 0.193 |
| 3 | coding | 3/3 | 1536 | 141.43 | 192.97 | 0.240 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 401.3566666666666, "power_w_max": 569.29, "memory_used_mib_max": 19670.0, "util_pct_mean": 66.33333333333333, "energy_j_sampled": 4757.223325}}, "energy_j_sampled_total": 4757.223325, "j_per_completion_token": 0.8056263039796783, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
