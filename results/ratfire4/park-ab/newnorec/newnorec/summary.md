# cell 5x96Ki  mix=homog:coding  (5 agents x 98304 ctx = 491520 positions)
requests 15: ok 15, errors 0 {}, cancelled 0 {}
wall 72.90 s, aggregate completion 48.75 tok/s, tokens prompt 1327149 cached 528482 completion 3554

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 15 | 13.380 | 6.173 | 32.083 | 36.820 | 38.004 |
| queue_s | 15 | 2.163 | 0.022 | 6.451 | 6.454 | 6.455 |
| itl_ms | 3444 | 44.907 | 0.023 | 21.089 | 309.365 | 9743.895 |
| tpot_ms | 15 | 43.706 | 50.099 | 82.699 | 87.878 | 89.172 |
| completion_s | 15 | 23.700 | 20.774 | 51.692 | 58.933 | 60.743 |

fairness (Jain): tok/s over wall 0.988, decode tok/s 0.974, prefill tok/s 0.844

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 768 | 10.54 | 21.89 | 6.173 |
| 1 | coding | 3/3 | 575 | 7.89 | 16.91 | 6.019 |
| 2 | coding | 3/3 | 768 | 10.54 | 26.41 | 12.586 |
| 3 | coding | 3/3 | 768 | 10.54 | 27.64 | 6.017 |
| 4 | coding | 3/3 | 675 | 9.26 | 22.86 | 11.702 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
