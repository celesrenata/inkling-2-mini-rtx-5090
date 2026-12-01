# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 14.35 s, aggregate completion 595.96 tok/s, tokens prompt 266619 cached 172032 completion 8550

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.734 | 0.150 | 4.912 | 4.912 | 4.912 |
| queue_s | 18 | 0.022 | 0.019 | 0.032 | 0.049 | 0.054 |
| itl_ms | 8432 | 6.127 | 0.051 | 19.649 | 57.964 | 707.657 |
| tpot_ms | 18 | 6.012 | 6.033 | 7.561 | 8.035 | 8.153 |
| completion_s | 18 | 4.611 | 3.644 | 8.136 | 8.415 | 8.485 |

fairness (Jain): tok/s over wall 0.994, decode tok/s 0.999, prefill tok/s 0.996

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1320 | 92.01 | 157.40 | 0.143 |
| 1 | coding | 3/3 | 1316 | 91.73 | 163.70 | 0.143 |
| 2 | coding | 3/3 | 1306 | 91.03 | 159.18 | 0.147 |
| 3 | coding | 3/3 | 1536 | 107.06 | 168.64 | 0.152 |
| 4 | coding | 3/3 | 1536 | 107.06 | 170.79 | 0.179 |
| 5 | coding | 3/3 | 1536 | 107.06 | 167.64 | 0.150 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
