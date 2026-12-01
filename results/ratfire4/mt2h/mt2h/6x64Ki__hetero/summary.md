# cell 6x64Ki  mix=hetero  (6 agents x 65536 ctx = 393216 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 53.10 s, aggregate completion 104.62 tok/s, tokens prompt 312904 cached 59723 completion 5555

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 2.180 | 2.474 | 4.009 | 5.647 | 6.057 |
| queue_s | 18 | 0.052 | 0.034 | 0.100 | 0.121 | 0.126 |
| itl_ms | 5418 | 45.492 | 4.196 | 19.487 | 1966.950 | 7231.355 |
| tpot_ms | 18 | 47.023 | 39.146 | 92.097 | 94.710 | 95.364 |
| completion_s | 18 | 15.888 | 14.445 | 28.841 | 35.396 | 37.035 |

fairness (Jain): tok/s over wall 0.945, decode tok/s 0.977, prefill tok/s 0.475

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 707 | 13.32 | 18.65 | 1.544 |
| 1 | coding | 3/3 | 1026 | 19.32 | 24.19 | 2.666 |
| 2 | reasoning | 3/3 | 699 | 13.16 | 18.26 | 1.294 |
| 3 | toolloop | 3/3 | 1200 | 22.60 | 24.45 | 0.247 |
| 4 | struct | 3/3 | 723 | 13.62 | 20.01 | 2.662 |
| 5 | coding | 3/3 | 1200 | 22.60 | 27.43 | 2.626 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
