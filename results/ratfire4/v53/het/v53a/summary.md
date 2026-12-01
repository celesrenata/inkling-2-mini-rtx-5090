# cell 6x16Ki  mix=hetero  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 14, errors 4 {"server_error:{'type': 'server_error', 'message': 'the engine ended (no exit status), last log line: basalt serve: prompt 2871 tokens = 2870 reused + 1 read in 0 ms (9321.4 tok/s), 0 generated in 0 ms (0.0 tok/s), ": 4}, cancelled 0 {}
wall 33.29 s, aggregate completion 261.33 tok/s, tokens prompt 113754 cached 41029 completion 8701

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 14 | 5.093 | 8.580 | 8.776 | 8.790 | 8.793 |
| queue_s | 14 | 3.772 | 6.299 | 7.465 | 7.466 | 7.466 |
| itl_ms | 8590 | 5.922 | 0.030 | 18.253 | 21.001 | 318.428 |
| tpot_ms | 14 | 6.260 | 6.223 | 8.633 | 9.727 | 10.000 |
| completion_s | 14 | 8.737 | 10.997 | 14.926 | 15.108 | 15.153 |

fairness (Jain): tok/s over wall 0.878, decode tok/s 0.955, prefill tok/s 0.449

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 2/3 | 1090 | 32.74 | 133.65 | 4.517 |
| 1 | coding | 3/3 | 2264 | 68.00 | 202.32 | 0.265 |
| 2 | reasoning | 3/3 | 734 | 22.05 | 151.14 | 0.235 |
| 3 | toolloop | 2/3 | 1491 | 44.78 | 157.48 | 8.684 |
| 4 | struct | 2/3 | 1106 | 33.22 | 128.95 | 4.516 |
| 5 | coding | 2/3 | 2016 | 60.55 | 227.91 | 8.675 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
