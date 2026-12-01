# cell 6x32Ki  mix=hetero  (6 agents x 32768 ctx = 196608 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.57 s, aggregate completion 543.27 tok/s, tokens prompt 163465 cached 71807 completion 7916

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.416 | 2.503 | 4.618 | 4.630 | 4.633 |
| queue_s | 12 | 0.017 | 0.017 | 0.021 | 0.022 | 0.022 |
| itl_ms | 7813 | 5.835 | 0.016 | 19.247 | 21.349 | 268.164 |
| tpot_ms | 12 | 6.174 | 6.061 | 8.446 | 9.386 | 9.621 |
| completion_s | 12 | 6.225 | 5.695 | 9.780 | 10.520 | 10.704 |

fairness (Jain): tok/s over wall 0.893, decode tok/s 0.976, prefill tok/s 0.519

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 2/2 | 1083 | 74.33 | 136.99 | 2.419 |
| 1 | coding | 2/2 | 1767 | 121.27 | 204.35 | 2.376 |
| 2 | reasoning | 2/2 | 537 | 36.85 | 155.74 | 2.374 |
| 3 | toolloop | 2/2 | 1656 | 113.65 | 171.11 | 2.450 |
| 4 | struct | 2/2 | 1090 | 74.81 | 147.43 | 2.504 |
| 5 | coding | 2/2 | 1783 | 122.37 | 204.59 | 2.372 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
