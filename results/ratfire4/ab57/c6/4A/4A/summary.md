# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 26.00 s, aggregate completion 907.87 tok/s, tokens prompt 172038 cached 73728 completion 23607

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.462 | 2.467 | 4.743 | 4.744 | 4.744 |
| queue_s | 12 | 0.016 | 0.017 | 0.021 | 0.022 | 0.022 |
| itl_ms | 23508 | 5.252 | 0.013 | 20.042 | 22.053 | 142.151 |
| tpot_ms | 12 | 5.279 | 5.375 | 6.099 | 6.586 | 6.708 |
| completion_s | 12 | 12.761 | 12.139 | 15.741 | 15.913 | 15.956 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.995, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 157.52 | 194.71 | 2.454 |
| 1 | coding | 2/2 | 4096 | 157.52 | 211.31 | 2.452 |
| 2 | coding | 2/2 | 3889 | 149.56 | 185.51 | 2.489 |
| 3 | coding | 2/2 | 4009 | 154.18 | 189.85 | 2.446 |
| 4 | coding | 2/2 | 4096 | 157.52 | 197.65 | 2.448 |
| 5 | coding | 2/2 | 3421 | 131.56 | 167.45 | 2.484 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
