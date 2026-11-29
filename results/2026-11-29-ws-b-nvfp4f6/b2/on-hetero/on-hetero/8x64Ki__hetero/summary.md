# cell 8x64Ki  mix=hetero  (8 agents x 65536 ctx = 524288 positions)
requests 32: ok 32, errors 0 {}, cancelled 0 {}
wall 45.36 s, aggregate completion 66.11 tok/s, tokens prompt 1149646 cached 489193 completion 2999

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 32 | 5.194 | 1.700 | 16.162 | 16.210 | 16.231 |
| queue_s | 32 | 0.007 | 0.006 | 0.015 | 0.017 | 0.018 |
| itl_ms | 2839 | 40.805 | 0.157 | 23.164 | 1333.801 | 2614.361 |
| tpot_ms | 32 | 56.664 | 38.625 | 111.930 | 138.255 | 147.273 |
| completion_s | 32 | 8.920 | 5.993 | 26.605 | 30.799 | 32.014 |

fairness (Jain): tok/s over wall 0.636, decode tok/s 0.860, prefill tok/s 0.593

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 4/4 | 212 | 4.67 | 17.99 | 1.702 |
| 1 | coding | 4/4 | 856 | 18.87 | 40.11 | 2.668 |
| 2 | reasoning | 4/4 | 110 | 2.42 | 10.67 | 1.668 |
| 3 | toolloop | 4/4 | 737 | 16.25 | 26.16 | 0.203 |
| 4 | struct | 4/4 | 216 | 4.76 | 18.28 | 1.688 |
| 5 | coding | 4/4 | 583 | 12.85 | 28.44 | 2.664 |
| 6 | reasoning | 4/4 | 77 | 1.70 | 14.69 | 1.424 |
| 7 | struct | 4/4 | 208 | 4.59 | 17.67 | 1.700 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 0, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
