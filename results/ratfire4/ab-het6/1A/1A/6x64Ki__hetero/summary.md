# cell 6x64Ki  mix=hetero  (6 agents x 65536 ctx = 393216 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.20 s, aggregate completion 398.26 tok/s, tokens prompt 272772 cached 162200 completion 5259

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.873 | 0.471 | 4.989 | 5.012 | 5.017 |
| queue_s | 18 | 0.045 | 0.037 | 0.080 | 0.080 | 0.080 |
| itl_ms | 5121 | 6.819 | 4.060 | 16.034 | 42.929 | 867.372 |
| tpot_ms | 18 | 6.844 | 6.679 | 9.954 | 10.228 | 10.296 |
| completion_s | 18 | 3.821 | 2.607 | 7.873 | 8.848 | 9.092 |

fairness (Jain): tok/s over wall 0.936, decode tok/s 0.990, prefill tok/s 0.540

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 716 | 54.22 | 135.82 | 0.601 |
| 1 | coding | 3/3 | 707 | 53.54 | 154.56 | 0.266 |
| 2 | reasoning | 3/3 | 713 | 53.99 | 129.72 | 0.640 |
| 3 | toolloop | 3/3 | 1200 | 90.87 | 154.21 | 0.239 |
| 4 | struct | 3/3 | 723 | 54.75 | 139.67 | 0.559 |
| 5 | coding | 3/3 | 1200 | 90.87 | 174.44 | 0.225 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
