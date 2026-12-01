# cell 6x16Ki  mix=hetero  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 25.68 s, aggregate completion 487.07 tok/s, tokens prompt 138169 cached 72332 completion 12510

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 3.200 | 0.280 | 9.062 | 9.083 | 9.088 |
| queue_s | 18 | 2.180 | 0.014 | 6.515 | 6.515 | 6.515 |
| itl_ms | 12363 | 6.229 | 0.027 | 19.130 | 22.036 | 298.365 |
| tpot_ms | 18 | 6.570 | 6.587 | 9.406 | 10.509 | 10.785 |
| completion_s | 18 | 7.486 | 5.157 | 15.511 | 16.680 | 16.972 |

fairness (Jain): tok/s over wall 0.906, decode tok/s 0.958, prefill tok/s 0.730

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 1627 | 63.35 | 126.29 | 0.273 |
| 1 | coding | 3/3 | 3001 | 116.84 | 193.86 | 0.327 |
| 2 | reasoning | 3/3 | 1104 | 42.98 | 126.94 | 0.244 |
| 3 | toolloop | 3/3 | 2656 | 103.41 | 165.38 | 0.286 |
| 4 | struct | 3/3 | 1634 | 63.62 | 132.86 | 0.271 |
| 5 | coding | 3/3 | 2488 | 96.87 | 209.89 | 0.274 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
