# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 24.82 s, aggregate completion 962.43 tok/s, tokens prompt 172166 cached 75776 completion 23889

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 2.476 | 2.481 | 4.757 | 4.760 | 4.761 |
| queue_s | 12 | 0.017 | 0.018 | 0.021 | 0.021 | 0.021 |
| itl_ms | 23793 | 4.748 | 0.015 | 19.242 | 21.190 | 140.999 |
| tpot_ms | 12 | 4.732 | 4.789 | 5.155 | 5.264 | 5.292 |
| completion_s | 12 | 11.900 | 11.031 | 15.134 | 15.243 | 15.270 |

fairness (Jain): tok/s over wall 0.997, decode tok/s 0.999, prefill tok/s 0.942

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 2/2 | 4096 | 165.02 | 206.15 | 2.479 |
| 1 | coding | 2/2 | 4085 | 164.57 | 208.79 | 2.489 |
| 2 | coding | 2/2 | 4096 | 165.02 | 222.17 | 2.489 |
| 3 | coding | 2/2 | 3479 | 140.16 | 210.50 | 2.470 |
| 4 | coding | 2/2 | 4037 | 162.64 | 204.93 | 2.485 |
| 5 | coding | 2/2 | 4096 | 165.02 | 215.05 | 2.442 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
