# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.57 s, aggregate completion 578.64 tok/s, tokens prompt 118617 cached 65573 completion 6116

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.896 | 0.230 | 2.273 | 2.274 | 2.274 |
| queue_s | 12 | 0.046 | 0.030 | 0.074 | 0.075 | 0.075 |
| itl_ms | 6033 | 5.034 | 1.172 | 14.022 | 19.437 | 638.694 |
| tpot_ms | 12 | 4.982 | 4.897 | 6.426 | 6.474 | 6.486 |
| completion_s | 12 | 3.428 | 2.965 | 5.086 | 5.488 | 5.588 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.987

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 145.32 | 197.41 | 0.183 |
| 1 | coding | 3/3 | 1508 | 142.67 | 191.81 | 0.255 |
| 2 | coding | 3/3 | 1536 | 145.32 | 202.03 | 0.183 |
| 3 | coding | 3/3 | 1536 | 145.32 | 213.42 | 0.285 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 400.52666666666664, "power_w_max": 531.87, "memory_used_mib_max": 22276.0, "util_pct_mean": 78.66666666666667, "energy_j_sampled": 4545.48941}}, "energy_j_sampled_total": 4545.48941, "j_per_completion_token": 0.7432127877697842, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
