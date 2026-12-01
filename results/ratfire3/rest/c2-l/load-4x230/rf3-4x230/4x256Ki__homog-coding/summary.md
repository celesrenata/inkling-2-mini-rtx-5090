# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 86.23 s, aggregate completion 18.39 tok/s, tokens prompt 922655 cached 0 completion 1586

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 81.848 | 81.849 | 81.863 | 81.864 | 81.864 |
| queue_s | 4 | 0.184 | 0.190 | 0.213 | 0.214 | 0.214 |
| itl_ms | 1554 | 8.604 | 4.081 | 21.887 | 30.988 | 854.930 |
| tpot_ms | 4 | 8.555 | 8.264 | 10.281 | 10.525 | 10.586 |
| completion_s | 4 | 85.198 | 85.362 | 86.185 | 86.224 | 86.234 |

fairness (Jain): tok/s over wall 0.922, decode tok/s 0.981, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 5.94 | 116.93 | 81.864 |
| 1 | coding | 1/1 | 281 | 3.26 | 94.47 | 81.854 |
| 2 | coding | 1/1 | 281 | 3.26 | 140.71 | 81.843 |
| 3 | coding | 1/1 | 512 | 5.94 | 125.39 | 81.830 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 41, "gpus": {"0": {"power_w_mean": 561.69, "power_w_max": 576.33, "memory_used_mib_max": 29573.0, "util_pct_mean": 98.65853658536585, "energy_j_sampled": 48879.94121000002}}, "energy_j_sampled_total": 48879.94121000002, "j_per_completion_token": 30.819635063051713, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 4, "contaminated": []}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
