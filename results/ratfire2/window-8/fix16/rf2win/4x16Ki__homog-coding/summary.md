# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.58 s, aggregate completion 578.18 tok/s, tokens prompt 118617 cached 65573 completion 6116

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.873 | 0.208 | 2.228 | 2.229 | 2.229 |
| queue_s | 12 | 0.042 | 0.037 | 0.070 | 0.076 | 0.077 |
| itl_ms | 6033 | 5.071 | 3.813 | 14.334 | 27.642 | 119.821 |
| tpot_ms | 12 | 5.019 | 4.958 | 6.310 | 6.343 | 6.352 |
| completion_s | 12 | 3.423 | 2.963 | 5.028 | 5.386 | 5.475 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 145.21 | 197.58 | 0.191 |
| 1 | coding | 3/3 | 1508 | 142.56 | 188.82 | 0.212 |
| 2 | coding | 3/3 | 1536 | 145.21 | 202.54 | 0.203 |
| 3 | coding | 3/3 | 1536 | 145.21 | 209.86 | 0.279 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 405.925, "power_w_max": 563.72, "memory_used_mib_max": 21420.0, "util_pct_mean": 72.33333333333333, "energy_j_sampled": 4676.754760000001}}, "energy_j_sampled_total": 4676.754760000001, "j_per_completion_token": 0.7646754022236757, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
