# cell 6x32Ki  mix=hetero  (6 agents x 32768 ctx = 196608 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 15.01 s, aggregate completion 543.92 tok/s, tokens prompt 163566 cached 71808 completion 8165

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.416 | 2.443 | 4.642 | 4.643 | 4.643 |
| queue_s | 12 | 0.016 | 0.016 | 0.025 | 0.026 | 0.027 |
| itl_ms | 8067 | 5.663 | 0.018 | 18.296 | 20.428 | 226.389 |
| tpot_ms | 12 | 5.921 | 6.462 | 7.705 | 8.169 | 8.285 |
| completion_s | 12 | 6.231 | 5.217 | 10.493 | 11.246 | 11.435 |

fairness (Jain): tok/s over wall 0.873, decode tok/s 0.973, prefill tok/s 0.529

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 2/2 | 1090 | 72.61 | 149.57 | 2.433 |
| 1 | coding | 2/2 | 1736 | 115.65 | 216.52 | 2.388 |
| 2 | reasoning | 2/2 | 483 | 32.18 | 152.84 | 2.392 |
| 3 | toolloop | 2/2 | 1757 | 117.04 | 173.50 | 2.445 |
| 4 | struct | 2/2 | 1099 | 73.21 | 142.63 | 2.442 |
| 5 | coding | 2/2 | 2000 | 133.23 | 209.38 | 2.394 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
