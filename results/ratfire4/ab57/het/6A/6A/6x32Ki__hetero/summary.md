# cell 6x32Ki  mix=hetero  (6 agents x 32768 ctx = 196608 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.79 s, aggregate completion 560.76 tok/s, tokens prompt 163359 cached 71807 completion 8292

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.416 | 2.451 | 4.620 | 4.631 | 4.634 |
| queue_s | 12 | 0.018 | 0.018 | 0.022 | 0.023 | 0.023 |
| itl_ms | 8194 | 5.661 | 0.018 | 19.793 | 21.841 | 307.948 |
| tpot_ms | 12 | 6.037 | 6.403 | 8.254 | 8.724 | 8.842 |
| completion_s | 12 | 6.291 | 5.828 | 10.528 | 11.125 | 11.275 |

fairness (Jain): tok/s over wall 0.861, decode tok/s 0.948, prefill tok/s 0.522

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 2/2 | 1099 | 74.32 | 139.94 | 2.422 |
| 1 | coding | 2/2 | 2048 | 138.50 | 224.93 | 2.378 |
| 2 | reasoning | 2/2 | 502 | 33.95 | 154.93 | 2.383 |
| 3 | toolloop | 2/2 | 1512 | 102.25 | 152.69 | 2.446 |
| 4 | struct | 2/2 | 1083 | 73.24 | 137.81 | 2.417 |
| 5 | coding | 2/2 | 2048 | 138.50 | 238.00 | 2.451 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
