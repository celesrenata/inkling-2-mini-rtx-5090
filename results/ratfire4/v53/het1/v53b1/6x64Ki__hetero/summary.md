# cell 6x64Ki  mix=hetero  (6 agents x 65536 ctx = 393216 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 29.90 s, aggregate completion 400.99 tok/s, tokens prompt 471643 cached 318234 completion 11988

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 3.534 | 0.667 | 9.468 | 9.470 | 9.471 |
| queue_s | 18 | 0.020 | 0.018 | 0.033 | 0.035 | 0.036 |
| itl_ms | 11832 | 7.809 | 0.033 | 19.937 | 22.594 | 1516.828 |
| tpot_ms | 18 | 8.134 | 7.661 | 11.896 | 13.074 | 13.369 |
| completion_s | 18 | 8.678 | 6.934 | 16.582 | 18.709 | 19.241 |

fairness (Jain): tok/s over wall 0.878, decode tok/s 0.976, prefill tok/s 0.604

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 1627 | 54.42 | 100.97 | 0.275 |
| 1 | coding | 3/3 | 2769 | 92.62 | 157.07 | 1.588 |
| 2 | reasoning | 3/3 | 704 | 23.55 | 120.61 | 0.450 |
| 3 | toolloop | 3/3 | 2656 | 88.84 | 134.85 | 0.411 |
| 4 | struct | 3/3 | 1634 | 54.66 | 105.77 | 0.483 |
| 5 | coding | 3/3 | 2598 | 86.90 | 144.23 | 0.667 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
