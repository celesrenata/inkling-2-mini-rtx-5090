# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.40 s, aggregate completion 505.36 tok/s, tokens prompt 158415 cached 98304 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.101 | 0.189 | 2.971 | 2.971 | 2.971 |
| queue_s | 12 | 0.051 | 0.051 | 0.069 | 0.069 | 0.069 |
| itl_ms | 5176 | 4.673 | 3.490 | 14.007 | 19.636 | 153.042 |
| tpot_ms | 12 | 4.641 | 4.835 | 5.787 | 5.998 | 6.051 |
| completion_s | 12 | 3.124 | 2.848 | 5.461 | 5.537 | 5.556 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 147.66 | 215.97 | 0.196 |
| 1 | coding | 3/3 | 1317 | 126.61 | 205.11 | 0.183 |
| 2 | coding | 3/3 | 1315 | 126.41 | 219.53 | 0.183 |
| 3 | coding | 3/3 | 1089 | 104.69 | 226.86 | 0.199 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
