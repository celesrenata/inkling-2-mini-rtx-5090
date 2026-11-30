# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 6.01 s, aggregate completion 255.68 tok/s, tokens prompt 39672 cached 46 completion 1536

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.729 | 0.715 | 0.756 | 0.759 | 0.760 |
| queue_s | 3 | 0.032 | 0.032 | 0.035 | 0.035 | 0.035 |
| itl_ms | 1518 | 2.513 | 0.057 | 7.973 | 13.331 | 28.205 |
| tpot_ms | 3 | 2.491 | 2.417 | 2.765 | 2.796 | 2.803 |
| completion_s | 3 | 2.002 | 1.950 | 2.125 | 2.140 | 2.144 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 255.68 | 401.48 | 0.715 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 379.3325, "power_w_max": 505.16, "memory_used_mib_max": 21154.0, "util_pct_mean": 75.25, "energy_j_sampled": 2491.8931549999998}}, "energy_j_sampled_total": 2491.8931549999998, "j_per_completion_token": 1.6223262727864582, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
