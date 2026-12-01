# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 5.52 s, aggregate completion 332.06 tok/s, tokens prompt 59192 cached 43008 completion 1832

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 0.272 | 0.088 | 0.716 | 0.805 | 0.827 |
| queue_s | 4 | 0.015 | 0.015 | 0.016 | 0.016 | 0.016 |
| itl_ms | 1802 | 2.449 | 0.038 | 8.161 | 14.056 | 25.973 |
| tpot_ms | 4 | 2.414 | 2.431 | 2.585 | 2.595 | 2.598 |
| completion_s | 4 | 1.379 | 1.394 | 1.504 | 1.517 | 1.520 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 4/4 | 1832 | 332.06 | 412.92 | 0.088 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
