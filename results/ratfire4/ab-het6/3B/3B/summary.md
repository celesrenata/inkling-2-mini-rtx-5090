# cell 6x64Ki  mix=hetero  (6 agents x 65536 ctx = 393216 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 12.77 s, aggregate completion 420.86 tok/s, tokens prompt 272927 cached 166313 completion 5376

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.848 | 0.386 | 5.013 | 5.060 | 5.072 |
| queue_s | 18 | 0.050 | 0.037 | 0.098 | 0.118 | 0.123 |
| itl_ms | 5240 | 6.597 | 4.206 | 17.597 | 51.749 | 570.009 |
| tpot_ms | 18 | 6.575 | 6.463 | 8.716 | 8.759 | 8.769 |
| completion_s | 18 | 3.787 | 2.782 | 7.573 | 8.256 | 8.427 |

fairness (Jain): tok/s over wall 0.952, decode tok/s 0.992, prefill tok/s 0.494

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 714 | 55.90 | 148.04 | 0.398 |
| 1 | coding | 3/3 | 1025 | 80.24 | 156.74 | 0.188 |
| 2 | reasoning | 3/3 | 705 | 55.19 | 131.51 | 0.192 |
| 3 | toolloop | 3/3 | 1200 | 93.94 | 171.74 | 0.583 |
| 4 | struct | 3/3 | 692 | 54.17 | 139.56 | 0.386 |
| 5 | coding | 3/3 | 1040 | 81.42 | 163.36 | 0.266 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
