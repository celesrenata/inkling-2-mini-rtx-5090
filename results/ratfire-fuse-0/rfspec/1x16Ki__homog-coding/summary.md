# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 5.20 s, aggregate completion 295.39 tok/s, tokens prompt 39606 cached 24576 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.356 | 0.151 | 0.741 | 0.793 | 0.806 |
| queue_s | 3 | 0.055 | 0.063 | 0.070 | 0.071 | 0.071 |
| itl_ms | 1518 | 2.718 | 0.064 | 8.030 | 12.637 | 28.055 |
| tpot_ms | 3 | 2.694 | 2.669 | 2.822 | 2.836 | 2.839 |
| completion_s | 3 | 1.733 | 1.602 | 2.070 | 2.111 | 2.122 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 295.39 | 371.20 | 0.151 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 309.5125, "power_w_max": 394.93, "memory_used_mib_max": 20826.0, "util_pct_mean": 75.25, "energy_j_sampled": 1668.0021000000002}}, "energy_j_sampled_total": 1668.0021000000002, "j_per_completion_token": 1.0859388671875, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
