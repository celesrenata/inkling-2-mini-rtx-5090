# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 25.95 s, aggregate completion 930.66 tok/s, tokens prompt 172046 cached 73728 completion 24151

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.440 | 2.453 | 4.694 | 4.701 | 4.703 |
| queue_s | 12 | 0.016 | 0.014 | 0.024 | 0.025 | 0.025 |
| itl_ms | 24050 | 4.895 | 0.016 | 18.822 | 20.551 | 140.677 |
| tpot_ms | 12 | 4.868 | 4.931 | 5.267 | 5.316 | 5.328 |
| completion_s | 12 | 12.254 | 11.911 | 15.317 | 15.530 | 15.583 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.999, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4088 | 157.53 | 202.14 | 2.432 |
| 1 | coding | 2/2 | 4096 | 157.84 | 204.83 | 2.428 |
| 2 | coding | 2/2 | 3679 | 141.77 | 206.49 | 2.438 |
| 3 | coding | 2/2 | 4096 | 157.84 | 194.44 | 2.445 |
| 4 | coding | 2/2 | 4096 | 157.84 | 205.44 | 2.432 |
| 5 | coding | 2/2 | 4096 | 157.84 | 218.02 | 2.467 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
