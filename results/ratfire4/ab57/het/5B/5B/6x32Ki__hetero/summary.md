# cell 6x32Ki  mix=hetero  (6 agents x 32768 ctx = 196608 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 15.10 s, aggregate completion 559.78 tok/s, tokens prompt 163423 cached 71815 completion 8450

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.430 | 2.479 | 4.626 | 4.638 | 4.641 |
| queue_s | 12 | 0.020 | 0.019 | 0.038 | 0.051 | 0.054 |
| itl_ms | 8350 | 5.776 | 0.021 | 19.035 | 22.065 | 355.944 |
| tpot_ms | 12 | 6.163 | 6.031 | 8.978 | 9.083 | 9.110 |
| completion_s | 12 | 6.458 | 6.424 | 9.763 | 10.477 | 10.656 |

fairness (Jain): tok/s over wall 0.913, decode tok/s 0.968, prefill tok/s 0.475

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 2/2 | 1106 | 73.27 | 144.54 | 2.459 |
| 1 | coding | 2/2 | 1820 | 120.57 | 204.21 | 2.375 |
| 2 | reasoning | 2/2 | 840 | 55.65 | 171.60 | 2.403 |
| 3 | toolloop | 2/2 | 1562 | 103.48 | 153.10 | 2.450 |
| 4 | struct | 2/2 | 1074 | 71.15 | 140.75 | 2.415 |
| 5 | coding | 2/2 | 2048 | 135.67 | 224.73 | 2.479 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
