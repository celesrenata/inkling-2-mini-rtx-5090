# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 263.38 s, aggregate completion 5.18 tok/s, tokens prompt 1032900 cached 0 completion 1365

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 80.167 | 74.024 | 94.961 | 97.912 | 98.649 |
| queue_s | 4 | 0.185 | 0.190 | 0.215 | 0.218 | 0.219 |
| itl_ms | 1335 | 510.479 | 4.040 | 24.174 | 24412.533 | 80979.577 |
| tpot_ms | 4 | 536.681 | 579.875 | 653.154 | 662.325 | 664.618 |
| completion_s | 4 | 250.571 | 250.411 | 263.275 | 263.353 | 263.372 |

fairness (Jain): tok/s over wall 0.923, decode tok/s 0.910, prefill tok/s 0.987

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 1.94 | 3.10 | 98.649 |
| 1 | coding | 1/1 | 280 | 1.06 | 1.70 | 73.984 |
| 2 | coding | 1/1 | 285 | 1.08 | 1.50 | 73.970 |
| 3 | coding | 1/1 | 288 | 1.09 | 1.75 | 74.063 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 4, "contaminated": []}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
