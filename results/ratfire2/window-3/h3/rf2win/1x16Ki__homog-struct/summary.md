# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.31 s, aggregate completion 307.64 tok/s, tokens prompt 971 cached 111 completion 404

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.078 | 0.079 | 0.081 | 0.081 | 0.081 |
| queue_s | 3 | 0.019 | 0.017 | 0.024 | 0.025 | 0.025 |
| itl_ms | 377 | 2.781 | 0.059 | 9.203 | 16.472 | 25.721 |
| tpot_ms | 3 | 2.687 | 2.556 | 2.993 | 3.032 | 3.042 |
| completion_s | 3 | 0.437 | 0.426 | 0.483 | 0.488 | 0.489 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 307.64 | 371.92 | 0.079 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 243.565, "power_w_max": 409.33, "memory_used_mib_max": 17584.0, "util_pct_mean": 21.5, "energy_j_sampled": 324.185015}}, "energy_j_sampled_total": 324.185015, "j_per_completion_token": 0.8024381559405941, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
