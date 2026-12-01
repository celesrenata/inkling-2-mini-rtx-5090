# cell 6x256Ki  mix=homog:coding  (6 agents x 262144 ctx = 1572864 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 181.33 s, aggregate completion 12.89 tok/s, tokens prompt 1006051 cached 0 completion 2338

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 66.341 | 64.157 | 74.006 | 76.629 | 77.285 |
| queue_s | 6 | 0.195 | 0.190 | 0.227 | 0.228 | 0.228 |
| itl_ms | 2294 | 287.124 | 5.060 | 26.104 | 12927.260 | 65110.168 |
| tpot_ms | 6 | 299.711 | 286.563 | 397.596 | 408.810 | 411.613 |
| completion_s | 6 | 176.141 | 180.506 | 181.237 | 181.292 | 181.306 |

fairness (Jain): tok/s over wall 0.931, decode tok/s 0.956, prefill tok/s 0.996

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 2.82 | 4.37 | 64.160 |
| 1 | coding | 1/1 | 282 | 1.56 | 3.14 | 64.167 |
| 2 | coding | 1/1 | 290 | 1.60 | 2.81 | 77.285 |
| 3 | coding | 1/1 | 460 | 2.54 | 3.93 | 64.154 |
| 4 | coding | 1/1 | 282 | 1.56 | 2.43 | 64.137 |
| 5 | coding | 1/1 | 512 | 2.82 | 4.36 | 64.146 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
