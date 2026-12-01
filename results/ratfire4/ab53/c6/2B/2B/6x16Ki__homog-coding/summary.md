# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 26.74 s, aggregate completion 895.56 tok/s, tokens prompt 172046 cached 73728 completion 23945

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.484 | 2.520 | 4.759 | 4.766 | 4.767 |
| queue_s | 12 | 0.016 | 0.016 | 0.022 | 0.022 | 0.023 |
| itl_ms | 23842 | 5.043 | 0.015 | 20.008 | 21.861 | 142.573 |
| tpot_ms | 12 | 5.017 | 5.052 | 5.453 | 5.550 | 5.575 |
| completion_s | 12 | 12.510 | 12.214 | 15.908 | 16.101 | 16.149 |

fairness (Jain): tok/s over wall 0.998, decode tok/s 0.998, prefill tok/s 0.978

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4088 | 152.89 | 195.53 | 2.469 |
| 1 | coding | 2/2 | 4096 | 153.19 | 198.34 | 2.465 |
| 2 | coding | 2/2 | 3679 | 137.60 | 198.43 | 2.463 |
| 3 | coding | 2/2 | 4096 | 153.19 | 187.98 | 2.478 |
| 4 | coding | 2/2 | 4096 | 153.19 | 200.82 | 2.520 |
| 5 | coding | 2/2 | 3890 | 145.49 | 215.09 | 2.507 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
