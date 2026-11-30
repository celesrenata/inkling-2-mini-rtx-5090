# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.03 s, aggregate completion 590.20 tok/s, tokens prompt 118617 cached 65573 completion 5921

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.855 | 0.181 | 2.208 | 2.208 | 2.209 |
| queue_s | 12 | 0.037 | 0.031 | 0.069 | 0.069 | 0.069 |
| itl_ms | 5835 | 4.775 | 1.814 | 14.035 | 19.745 | 140.189 |
| tpot_ms | 12 | 4.736 | 5.116 | 6.027 | 6.334 | 6.410 |
| completion_s | 12 | 3.178 | 3.014 | 5.089 | 5.404 | 5.483 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.993, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 153.11 | 205.01 | 0.174 |
| 1 | coding | 3/3 | 1313 | 130.88 | 190.32 | 0.181 |
| 2 | coding | 3/3 | 1536 | 153.11 | 238.65 | 0.177 |
| 3 | coding | 3/3 | 1536 | 153.11 | 216.04 | 0.202 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 409.955, "power_w_max": 539.9, "memory_used_mib_max": 19558.0, "util_pct_mean": 82.66666666666667, "energy_j_sampled": 4398.615139999999}}, "energy_j_sampled_total": 4398.615139999999, "j_per_completion_token": 0.7428838270562403, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
