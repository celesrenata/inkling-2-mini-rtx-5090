# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.14 s, aggregate completion 605.70 tok/s, tokens prompt 118617 cached 65573 completion 6144

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.850 | 0.177 | 2.212 | 2.212 | 2.212 |
| queue_s | 12 | 0.046 | 0.029 | 0.084 | 0.084 | 0.084 |
| itl_ms | 6052 | 4.808 | 3.299 | 13.975 | 20.269 | 177.577 |
| tpot_ms | 12 | 4.747 | 4.922 | 5.792 | 5.918 | 5.949 |
| completion_s | 12 | 3.276 | 2.936 | 4.985 | 5.199 | 5.252 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 151.43 | 204.08 | 0.181 |
| 1 | coding | 3/3 | 1536 | 151.43 | 201.70 | 0.173 |
| 2 | coding | 3/3 | 1536 | 151.43 | 212.51 | 0.184 |
| 3 | coding | 3/3 | 1536 | 151.43 | 226.09 | 0.169 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
