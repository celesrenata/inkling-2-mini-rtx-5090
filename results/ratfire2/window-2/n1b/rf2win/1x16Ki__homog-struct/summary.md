# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.29 s, aggregate completion 326.92 tok/s, tokens prompt 971 cached 111 completion 421

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.071 | 0.068 | 0.076 | 0.077 | 0.077 |
| queue_s | 3 | 0.017 | 0.016 | 0.022 | 0.023 | 0.023 |
| itl_ms | 391 | 2.707 | 0.111 | 8.576 | 14.096 | 16.181 |
| tpot_ms | 3 | 2.572 | 2.585 | 2.686 | 2.695 | 2.698 |
| completion_s | 3 | 0.429 | 0.417 | 0.454 | 0.457 | 0.458 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 421 | 326.92 | 388.78 | 0.068 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 231.27, "power_w_max": 391.3, "memory_used_mib_max": 20684.0, "util_pct_mean": 46.5, "energy_j_sampled": 302.9637}}, "energy_j_sampled_total": 302.9637, "j_per_completion_token": 0.7196287410926366, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
