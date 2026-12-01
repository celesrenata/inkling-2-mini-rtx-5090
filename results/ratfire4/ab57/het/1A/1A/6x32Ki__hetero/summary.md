# cell 6x32Ki  mix=hetero  (6 agents x 32768 ctx = 196608 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.47 s, aggregate completion 515.25 tok/s, tokens prompt 163246 cached 71810 completion 7455

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.404 | 2.426 | 4.627 | 4.639 | 4.642 |
| queue_s | 12 | 0.016 | 0.016 | 0.022 | 0.023 | 0.023 |
| itl_ms | 7356 | 5.950 | 0.020 | 19.159 | 22.197 | 262.825 |
| tpot_ms | 12 | 6.052 | 6.521 | 8.017 | 8.839 | 9.044 |
| completion_s | 12 | 6.062 | 5.124 | 10.887 | 11.183 | 11.257 |

fairness (Jain): tok/s over wall 0.902, decode tok/s 0.985, prefill tok/s 0.525

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 2/2 | 1090 | 75.34 | 153.09 | 2.428 |
| 1 | coding | 2/2 | 1850 | 127.86 | 190.33 | 2.378 |
| 2 | reasoning | 2/2 | 529 | 36.56 | 158.74 | 2.379 |
| 3 | toolloop | 2/2 | 1526 | 105.47 | 161.86 | 2.444 |
| 4 | struct | 2/2 | 1108 | 76.58 | 144.52 | 2.419 |
| 5 | coding | 2/2 | 1352 | 93.44 | 201.83 | 2.373 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
