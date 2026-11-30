# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 12.80 s, aggregate completion 465.69 tok/s, tokens prompt 118617 cached 65573 completion 5961

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.309 | 0.314 | 3.392 | 3.392 | 3.392 |
| queue_s | 12 | 0.032 | 0.029 | 0.048 | 0.062 | 0.065 |
| itl_ms | 5881 | 5.661 | 4.037 | 15.884 | 21.437 | 178.381 |
| tpot_ms | 12 | 5.591 | 5.267 | 7.155 | 7.379 | 7.435 |
| completion_s | 12 | 4.086 | 3.748 | 6.513 | 6.515 | 6.516 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.986

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 120.00 | 171.15 | 0.228 |
| 1 | coding | 3/3 | 1410 | 110.15 | 172.76 | 0.395 |
| 2 | coding | 3/3 | 1479 | 115.54 | 175.26 | 0.228 |
| 3 | coding | 3/3 | 1536 | 120.00 | 196.67 | 0.398 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 464.19571428571425, "power_w_max": 569.89, "memory_used_mib_max": 15556.0, "util_pct_mean": 82.42857142857143, "energy_j_sampled": 6278.088834999999}}, "energy_j_sampled_total": 6278.088834999999, "j_per_completion_token": 1.0531938995135042, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
