# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.92 s, aggregate completion 376.45 tok/s, tokens prompt 158436 cached 24722 completion 5617

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.454 | 0.800 | 2.945 | 2.947 | 2.947 |
| queue_s | 12 | 0.049 | 0.041 | 0.072 | 0.073 | 0.073 |
| itl_ms | 5533 | 7.200 | 4.316 | 14.587 | 20.207 | 712.736 |
| tpot_ms | 12 | 7.046 | 6.658 | 9.240 | 9.517 | 9.586 |
| completion_s | 12 | 4.778 | 4.886 | 6.646 | 7.000 | 7.088 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.998, prefill tok/s 0.854

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1315 | 88.13 | 135.70 | 0.806 |
| 1 | coding | 3/3 | 1478 | 99.06 | 149.00 | 0.774 |
| 2 | coding | 3/3 | 1507 | 101.00 | 144.31 | 0.793 |
| 3 | coding | 3/3 | 1317 | 88.27 | 132.76 | 0.814 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 444.05875, "power_w_max": 559.54, "memory_used_mib_max": 21592.0, "util_pct_mean": 96.875, "energy_j_sampled": 6904.2347599999985}}, "energy_j_sampled_total": 6904.2347599999985, "j_per_completion_token": 1.2291676624532666, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
