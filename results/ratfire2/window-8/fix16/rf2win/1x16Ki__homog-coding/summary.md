# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.61 s, aggregate completion 333.31 tok/s, tokens prompt 29568 cached 16384 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.284 | 0.134 | 0.539 | 0.575 | 0.584 |
| queue_s | 3 | 0.030 | 0.032 | 0.033 | 0.033 | 0.033 |
| itl_ms | 1511 | 2.485 | 0.043 | 7.978 | 12.115 | 205.272 |
| tpot_ms | 3 | 2.449 | 2.572 | 2.719 | 2.732 | 2.735 |
| completion_s | 3 | 1.535 | 1.447 | 1.928 | 1.971 | 1.982 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 333.31 | 408.29 | 0.134 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 427.6475, "power_w_max": 442.57, "memory_used_mib_max": 21038.0, "util_pct_mean": 98.0, "energy_j_sampled": 1964.7737699999998}}, "energy_j_sampled_total": 1964.7737699999998, "j_per_completion_token": 1.27914958984375, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
