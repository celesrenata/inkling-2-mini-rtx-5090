# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 24.63 s, aggregate completion 990.05 tok/s, tokens prompt 172072 cached 75776 completion 24383

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.452 | 2.464 | 4.727 | 4.735 | 4.738 |
| queue_s | 12 | 0.015 | 0.015 | 0.019 | 0.020 | 0.020 |
| itl_ms | 24290 | 4.690 | 0.008 | 19.116 | 21.033 | 139.908 |
| tpot_ms | 12 | 4.674 | 4.693 | 5.271 | 5.321 | 5.334 |
| completion_s | 12 | 11.947 | 11.848 | 15.470 | 15.619 | 15.656 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.965

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4073 | 165.38 | 216.63 | 2.452 |
| 1 | coding | 2/2 | 4096 | 166.31 | 207.65 | 2.454 |
| 2 | coding | 2/2 | 4005 | 162.62 | 206.85 | 2.433 |
| 3 | coding | 2/2 | 4017 | 163.11 | 213.05 | 2.465 |
| 4 | coding | 2/2 | 4096 | 166.31 | 216.43 | 2.443 |
| 5 | coding | 2/2 | 4096 | 166.31 | 223.45 | 2.465 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
