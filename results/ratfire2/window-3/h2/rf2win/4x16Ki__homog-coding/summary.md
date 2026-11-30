# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.70 s, aggregate completion 532.31 tok/s, tokens prompt 118617 cached 65573 completion 5695

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.011 | 0.213 | 2.626 | 2.626 | 2.626 |
| queue_s | 12 | 0.040 | 0.032 | 0.070 | 0.071 | 0.071 |
| itl_ms | 5612 | 4.998 | 2.145 | 14.281 | 21.015 | 140.425 |
| tpot_ms | 12 | 4.982 | 4.922 | 6.196 | 6.339 | 6.375 |
| completion_s | 12 | 3.352 | 2.832 | 5.396 | 5.531 | 5.565 |

fairness (Jain): tok/s over wall 0.982, decode tok/s 1.000, prefill tok/s 0.995

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 143.57 | 201.89 | 0.194 |
| 1 | coding | 3/3 | 1087 | 101.60 | 201.36 | 0.195 |
| 2 | coding | 3/3 | 1536 | 143.57 | 205.99 | 0.243 |
| 3 | coding | 3/3 | 1536 | 143.57 | 199.81 | 0.207 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 441.58500000000004, "power_w_max": 567.96, "memory_used_mib_max": 18922.0, "util_pct_mean": 97.83333333333333, "energy_j_sampled": 5026.6254}}, "energy_j_sampled_total": 5026.6254, "j_per_completion_token": 0.882638349429324, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
