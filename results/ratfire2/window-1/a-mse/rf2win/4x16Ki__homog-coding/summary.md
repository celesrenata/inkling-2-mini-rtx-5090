# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.00 s, aggregate completion 591.89 tok/s, tokens prompt 118617 cached 65573 completion 5921

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.857 | 0.176 | 2.221 | 2.221 | 2.221 |
| queue_s | 12 | 0.032 | 0.029 | 0.049 | 0.062 | 0.065 |
| itl_ms | 5835 | 4.753 | 1.864 | 14.003 | 19.768 | 142.894 |
| tpot_ms | 12 | 4.714 | 5.094 | 6.014 | 6.324 | 6.401 |
| completion_s | 12 | 3.170 | 3.022 | 5.109 | 5.416 | 5.492 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.992, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 153.55 | 206.31 | 0.180 |
| 1 | coding | 3/3 | 1313 | 131.25 | 189.56 | 0.172 |
| 2 | coding | 3/3 | 1536 | 153.55 | 243.19 | 0.215 |
| 3 | coding | 3/3 | 1536 | 153.55 | 215.54 | 0.169 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 404.1333333333334, "power_w_max": 546.62, "memory_used_mib_max": 19634.0, "util_pct_mean": 82.66666666666667, "energy_j_sampled": 4341.47102}}, "energy_j_sampled_total": 4341.47102, "j_per_completion_token": 0.7332327343354164, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
