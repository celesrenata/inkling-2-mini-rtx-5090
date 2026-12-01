# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 227.55 s, aggregate completion 7.77 tok/s, tokens prompt 1032716 cached 0 completion 1767

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 77.451 | 70.531 | 94.158 | 97.483 | 98.315 |
| queue_s | 4 | 0.213 | 0.211 | 0.223 | 0.225 | 0.225 |
| itl_ms | 1739 | 328.801 | 4.178 | 20.006 | 37.361 | 77214.846 |
| tpot_ms | 4 | 338.250 | 326.381 | 432.394 | 444.404 | 447.406 |
| completion_s | 4 | 220.418 | 226.545 | 227.388 | 227.487 | 227.512 |

fairness (Jain): tok/s over wall 0.961, decode tok/s 0.961, prefill tok/s 0.983

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 2.25 | 3.96 | 98.315 |
| 1 | coding | 1/1 | 450 | 1.98 | 2.88 | 70.458 |
| 2 | coding | 1/1 | 512 | 2.25 | 3.27 | 70.604 |
| 3 | coding | 1/1 | 293 | 1.29 | 2.24 | 70.429 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
