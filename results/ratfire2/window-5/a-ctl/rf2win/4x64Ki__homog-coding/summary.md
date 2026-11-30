# cell 4x64Ki  mix=homog:coding  (4 agents x 65536 ctx = 262144 positions)
requests 8: ok 8, errors 0 {}, cancelled 0 {}
wall 16.97 s, aggregate completion 228.30 tok/s, tokens prompt 314794 cached 116783 completion 3875

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 8 | 4.138 | 4.685 | 7.027 | 7.027 | 7.027 |
| queue_s | 8 | 0.077 | 0.083 | 0.097 | 0.097 | 0.097 |
| itl_ms | 3825 | 8.575 | 4.023 | 15.096 | 20.120 | 2229.385 |
| tpot_ms | 8 | 8.288 | 7.471 | 13.557 | 13.580 | 13.586 |
| completion_s | 8 | 8.241 | 8.174 | 11.485 | 12.141 | 12.305 |

fairness (Jain): tok/s over wall 0.990, decode tok/s 0.993, prefill tok/s 0.583

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 1024 | 60.33 | 133.84 | 4.668 |
| 1 | coding | 2/2 | 1024 | 60.33 | 108.82 | 3.588 |
| 2 | coding | 2/2 | 803 | 47.31 | 120.11 | 4.687 |
| 3 | coding | 2/2 | 1024 | 60.33 | 111.98 | 3.610 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 9, "gpus": {"0": {"power_w_mean": 470.20444444444445, "power_w_max": 571.96, "memory_used_mib_max": 21212.0, "util_pct_mean": 87.33333333333333, "energy_j_sampled": 8513.36904}}, "energy_j_sampled_total": 8513.36904, "j_per_completion_token": 2.196998461935484, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
