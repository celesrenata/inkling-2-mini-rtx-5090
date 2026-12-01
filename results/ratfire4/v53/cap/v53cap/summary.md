# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 98.74 s, aggregate completion 16.20 tok/s, tokens prompt 1032610 cached 0 completion 1600

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 93.198 | 93.197 | 93.213 | 93.214 | 93.215 |
| queue_s | 4 | 0.072 | 0.071 | 0.078 | 0.079 | 0.079 |
| itl_ms | 1568 | 12.555 | 0.053 | 25.904 | 29.958 | 1765.580 |
| tpot_ms | 4 | 13.014 | 12.998 | 15.257 | 15.267 | 15.269 |
| completion_s | 4 | 98.142 | 98.142 | 98.717 | 98.718 | 98.719 |

fairness (Jain): tok/s over wall 0.927, decode tok/s 0.972, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 286 | 2.90 | 65.49 | 93.215 |
| 1 | coding | 1/1 | 512 | 5.19 | 92.69 | 93.206 |
| 2 | coding | 1/1 | 290 | 2.94 | 65.86 | 93.188 |
| 3 | coding | 1/1 | 512 | 5.19 | 92.48 | 93.183 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
