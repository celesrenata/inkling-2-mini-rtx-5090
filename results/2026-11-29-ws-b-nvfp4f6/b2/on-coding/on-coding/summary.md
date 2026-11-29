# cell 8x64Ki  mix=homog:coding  (8 agents x 65536 ctx = 524288 positions)
requests 32: ok 32, errors 0 {}, cancelled 0 {}
wall 98.51 s, aggregate completion 56.56 tok/s, tokens prompt 1901112 cached 481206 completion 5572

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 32 | 10.672 | 5.304 | 28.759 | 28.764 | 28.765 |
| queue_s | 32 | 0.010 | 0.006 | 0.024 | 0.025 | 0.025 |
| itl_ms | 5392 | 74.441 | 0.319 | 27.244 | 2616.787 | 7778.252 |
| tpot_ms | 32 | 72.831 | 84.625 | 117.444 | 123.687 | 125.589 |
| completion_s | 32 | 23.401 | 24.060 | 43.595 | 49.097 | 51.554 |

fairness (Jain): tok/s over wall 0.945, decode tok/s 0.967, prefill tok/s 0.953

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 4/4 | 389 | 3.95 | 10.21 | 4.014 |
| 1 | coding | 4/4 | 698 | 7.09 | 15.44 | 7.874 |
| 2 | coding | 4/4 | 812 | 8.24 | 13.27 | 2.724 |
| 3 | coding | 4/4 | 993 | 10.08 | 18.36 | 6.603 |
| 4 | coding | 4/4 | 593 | 6.02 | 11.32 | 5.271 |
| 5 | coding | 4/4 | 623 | 6.32 | 11.87 | 5.309 |
| 6 | coding | 4/4 | 650 | 6.60 | 12.32 | 5.276 |
| 7 | coding | 4/4 | 814 | 8.26 | 15.20 | 6.574 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 0, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
