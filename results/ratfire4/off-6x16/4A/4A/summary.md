# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.24 s, aggregate completion 623.10 tok/s, tokens prompt 266529 cached 172032 completion 8873

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.733 | 0.149 | 4.917 | 4.918 | 4.918 |
| queue_s | 18 | 0.020 | 0.016 | 0.030 | 0.042 | 0.045 |
| itl_ms | 8759 | 5.835 | 0.048 | 19.869 | 49.294 | 133.589 |
| tpot_ms | 18 | 5.799 | 5.841 | 7.266 | 7.613 | 7.699 |
| completion_s | 18 | 4.576 | 3.337 | 8.251 | 8.522 | 8.590 |

fairness (Jain): tok/s over wall 0.997, decode tok/s 0.992, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1481 | 104.00 | 163.72 | 0.147 |
| 1 | coding | 3/3 | 1536 | 107.87 | 200.96 | 0.141 |
| 2 | coding | 3/3 | 1315 | 92.35 | 151.47 | 0.157 |
| 3 | coding | 3/3 | 1469 | 103.16 | 166.57 | 0.150 |
| 4 | coding | 3/3 | 1536 | 107.87 | 176.06 | 0.139 |
| 5 | coding | 3/3 | 1536 | 107.87 | 183.72 | 0.152 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
