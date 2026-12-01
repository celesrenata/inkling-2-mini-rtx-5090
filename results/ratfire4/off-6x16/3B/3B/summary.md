# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.59 s, aggregate completion 616.64 tok/s, tokens prompt 266640 cached 172032 completion 8995

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.739 | 0.151 | 4.921 | 4.922 | 4.922 |
| queue_s | 18 | 0.020 | 0.018 | 0.029 | 0.029 | 0.029 |
| itl_ms | 8875 | 5.739 | 0.046 | 19.946 | 47.818 | 187.581 |
| tpot_ms | 18 | 5.696 | 5.617 | 7.461 | 8.176 | 8.355 |
| completion_s | 18 | 4.572 | 3.265 | 8.306 | 8.319 | 8.322 |

fairness (Jain): tok/s over wall 0.997, decode tok/s 0.999, prefill tok/s 0.989

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 105.30 | 187.95 | 0.153 |
| 1 | coding | 3/3 | 1536 | 105.30 | 165.22 | 0.218 |
| 2 | coding | 3/3 | 1536 | 105.30 | 175.10 | 0.149 |
| 3 | coding | 3/3 | 1536 | 105.30 | 174.75 | 0.139 |
| 4 | coding | 3/3 | 1536 | 105.30 | 175.58 | 0.147 |
| 5 | coding | 3/3 | 1315 | 90.15 | 180.04 | 0.140 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
