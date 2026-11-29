# cell 8x64Ki  mix=hetero  (8 agents x 65536 ctx = 524288 positions)
requests 32: ok 32, errors 0 {}, cancelled 0 {}
wall 70.48 s, aggregate completion 40.61 tok/s, tokens prompt 1148158 cached 0 completion 2862

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 32 | 9.568 | 8.028 | 17.237 | 17.242 | 17.244 |
| queue_s | 32 | 0.007 | 0.006 | 0.015 | 0.018 | 0.018 |
| itl_ms | 2696 | 53.016 | 0.167 | 23.321 | 2345.463 | 12778.906 |
| tpot_ms | 32 | 75.490 | 27.779 | 174.840 | 744.645 | 989.158 |
| completion_s | 32 | 14.151 | 10.801 | 28.157 | 45.515 | 53.311 |

fairness (Jain): tok/s over wall 0.685, decode tok/s 0.855, prefill tok/s 0.754

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 4/4 | 208 | 2.95 | 35.06 | 10.431 |
| 1 | coding | 4/4 | 766 | 10.87 | 24.02 | 8.930 |
| 2 | reasoning | 4/4 | 169 | 2.40 | 28.67 | 10.423 |
| 3 | toolloop | 4/4 | 713 | 10.12 | 15.66 | 3.192 |
| 4 | struct | 4/4 | 204 | 2.89 | 34.22 | 10.420 |
| 5 | coding | 4/4 | 480 | 6.81 | 17.44 | 8.240 |
| 6 | reasoning | 4/4 | 114 | 1.62 | 5.75 | 5.234 |
| 7 | struct | 4/4 | 208 | 2.95 | 34.98 | 10.423 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 0, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
