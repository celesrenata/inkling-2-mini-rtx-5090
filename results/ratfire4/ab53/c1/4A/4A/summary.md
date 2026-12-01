# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 2: ok 2, errors 0 {}, cancelled 0 {}
wall 9.25 s, aggregate completion 442.75 tok/s, tokens prompt 28618 cached 12288 completion 4096

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 2 | 0.462 | 0.462 | 0.756 | 0.782 | 0.789 |
| queue_s | 2 | 0.012 | 0.012 | 0.014 | 0.014 | 0.014 |
| itl_ms | 4082 | 2.038 | 0.035 | 8.096 | 10.056 | 26.007 |
| tpot_ms | 2 | 2.033 | 2.033 | 2.055 | 2.057 | 2.058 |
| completion_s | 2 | 4.624 | 4.624 | 4.963 | 4.993 | 5.001 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 442.75 | 491.80 | 0.462 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
