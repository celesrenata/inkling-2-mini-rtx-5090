# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.47 s, aggregate completion 502.18 tok/s, tokens prompt 158415 cached 98304 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.105 | 0.186 | 2.980 | 2.981 | 2.981 |
| queue_s | 12 | 0.047 | 0.037 | 0.072 | 0.075 | 0.075 |
| itl_ms | 5176 | 4.808 | 3.224 | 12.244 | 18.051 | 662.332 |
| tpot_ms | 12 | 4.776 | 4.790 | 5.709 | 5.769 | 5.784 |
| completion_s | 12 | 3.186 | 2.918 | 5.427 | 5.432 | 5.433 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 1.000, prefill tok/s 0.995

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 146.73 | 213.74 | 0.182 |
| 1 | coding | 3/3 | 1317 | 125.81 | 202.36 | 0.220 |
| 2 | coding | 3/3 | 1315 | 125.62 | 212.17 | 0.157 |
| 3 | coding | 3/3 | 1089 | 104.03 | 212.00 | 0.190 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
