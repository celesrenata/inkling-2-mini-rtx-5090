# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.62 s, aggregate completion 332.40 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.280 | 0.131 | 0.534 | 0.570 | 0.579 |
| queue_s | 3 | 0.026 | 0.024 | 0.030 | 0.030 | 0.030 |
| itl_ms | 1511 | 2.499 | 0.056 | 7.950 | 11.770 | 21.768 |
| tpot_ms | 3 | 2.465 | 2.526 | 2.774 | 2.796 | 2.802 |
| completion_s | 3 | 1.540 | 1.422 | 1.952 | 1.999 | 2.011 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 332.40 | 405.69 | 0.131 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 357.125, "power_w_max": 428.37, "memory_used_mib_max": 20776.0, "util_pct_mean": 77.5, "energy_j_sampled": 1644.38074}}, "energy_j_sampled_total": 1644.38074, "j_per_completion_token": 1.0705603776041668, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
