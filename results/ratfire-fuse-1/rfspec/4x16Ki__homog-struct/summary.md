# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.76 s, aggregate completion 582.51 tok/s, tokens prompt 5170 cached 429 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.178 | 0.175 | 0.263 | 0.263 | 0.263 |
| queue_s | 12 | 0.024 | 0.023 | 0.031 | 0.031 | 0.031 |
| itl_ms | 1503 | 5.645 | 4.489 | 13.569 | 59.383 | 127.811 |
| tpot_ms | 12 | 5.362 | 5.481 | 6.202 | 6.418 | 6.472 |
| completion_s | 12 | 0.892 | 0.894 | 1.063 | 1.158 | 1.182 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.978

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 146.35 | 190.39 | 0.197 |
| 1 | struct | 3/3 | 395 | 143.09 | 191.45 | 0.197 |
| 2 | struct | 3/3 | 407 | 147.44 | 176.55 | 0.108 |
| 3 | struct | 3/3 | 402 | 145.63 | 187.92 | 0.113 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 315.03000000000003, "power_w_max": 435.93, "memory_used_mib_max": 21014.0, "util_pct_mean": 61.333333333333336, "energy_j_sampled": 816.636}}, "energy_j_sampled_total": 816.636, "j_per_completion_token": 0.5078582089552238, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
