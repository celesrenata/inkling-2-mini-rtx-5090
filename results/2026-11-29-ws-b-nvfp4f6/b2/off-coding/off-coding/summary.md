# cell 8x64Ki  mix=homog:coding  (8 agents x 65536 ctx = 524288 positions)
requests 32: ok 32, errors 0 {}, cancelled 0 {}
wall 125.32 s, aggregate completion 40.10 tok/s, tokens prompt 1900480 cached 0 completion 5025

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 32 | 12.716 | 7.285 | 32.186 | 32.193 | 32.195 |
| queue_s | 32 | 0.011 | 0.006 | 0.027 | 0.029 | 0.029 |
| itl_ms | 4857 | 98.198 | 0.281 | 26.623 | 3607.942 | 14341.381 |
| tpot_ms | 32 | 99.345 | 103.052 | 211.321 | 259.575 | 263.482 |
| completion_s | 32 | 28.425 | 22.478 | 62.312 | 68.977 | 70.172 |

fairness (Jain): tok/s over wall 0.872, decode tok/s 0.975, prefill tok/s 0.980

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 4/4 | 509 | 4.06 | 8.15 | 9.069 |
| 1 | coding | 4/4 | 518 | 4.13 | 8.29 | 9.051 |
| 2 | coding | 4/4 | 304 | 2.43 | 8.41 | 10.849 |
| 3 | coding | 4/4 | 1007 | 8.04 | 12.22 | 3.697 |
| 4 | coding | 4/4 | 790 | 6.30 | 10.14 | 5.492 |
| 5 | coding | 4/4 | 923 | 7.36 | 11.77 | 5.500 |
| 6 | coding | 4/4 | 351 | 2.80 | 8.11 | 7.296 |
| 7 | coding | 4/4 | 623 | 4.97 | 9.90 | 9.067 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 0, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
