# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.19 s, aggregate completion 320.13 tok/s, tokens prompt 971 cached 111 completion 382

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.075 | 0.073 | 0.078 | 0.078 | 0.079 |
| queue_s | 3 | 0.019 | 0.018 | 0.022 | 0.023 | 0.023 |
| itl_ms | 355 | 2.625 | 0.047 | 8.454 | 15.844 | 31.006 |
| tpot_ms | 3 | 2.553 | 2.547 | 2.611 | 2.617 | 2.619 |
| completion_s | 3 | 0.397 | 0.402 | 0.410 | 0.411 | 0.411 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 382 | 320.13 | 391.76 | 0.073 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 229.01999999999998, "power_w_max": 389.44, "memory_used_mib_max": 18846.0, "util_pct_mean": 43.0, "energy_j_sampled": 277.57223999999997}}, "energy_j_sampled_total": 277.57223999999997, "j_per_completion_token": 0.7266289005235601, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
