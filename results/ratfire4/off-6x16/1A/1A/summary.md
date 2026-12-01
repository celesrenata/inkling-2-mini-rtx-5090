# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.98 s, aggregate completion 596.45 tok/s, tokens prompt 266298 cached 172032 completion 8936

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.732 | 0.155 | 4.892 | 4.893 | 4.893 |
| queue_s | 18 | 0.020 | 0.018 | 0.030 | 0.043 | 0.046 |
| itl_ms | 8814 | 6.186 | 0.050 | 19.642 | 23.052 | 669.176 |
| tpot_ms | 18 | 6.119 | 6.411 | 7.276 | 7.493 | 7.548 |
| completion_s | 18 | 4.764 | 3.742 | 8.291 | 8.413 | 8.443 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.997, prefill tok/s 0.996

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1289 | 86.04 | 151.57 | 0.180 |
| 1 | coding | 3/3 | 1536 | 102.52 | 175.34 | 0.160 |
| 2 | coding | 3/3 | 1530 | 102.12 | 155.88 | 0.151 |
| 3 | coding | 3/3 | 1536 | 102.52 | 158.60 | 0.225 |
| 4 | coding | 3/3 | 1528 | 101.99 | 168.24 | 0.146 |
| 5 | coding | 3/3 | 1517 | 101.25 | 171.84 | 0.149 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
