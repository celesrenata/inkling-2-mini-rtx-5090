# cell 6x64Ki  mix=hetero  (6 agents x 65536 ctx = 393216 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 12.88 s, aggregate completion 437.49 tok/s, tokens prompt 272864 cached 166293 completion 5636

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.800 | 0.238 | 4.960 | 4.962 | 4.963 |
| queue_s | 18 | 0.058 | 0.072 | 0.119 | 0.121 | 0.121 |
| itl_ms | 5499 | 6.512 | 4.337 | 16.665 | 53.314 | 269.196 |
| tpot_ms | 18 | 6.491 | 6.523 | 8.522 | 8.978 | 9.092 |
| completion_s | 18 | 3.803 | 2.520 | 7.703 | 8.410 | 8.587 |

fairness (Jain): tok/s over wall 0.951, decode tok/s 0.995, prefill tok/s 0.517

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 716 | 55.58 | 148.83 | 0.248 |
| 1 | coding | 3/3 | 1035 | 80.34 | 162.20 | 0.183 |
| 2 | reasoning | 3/3 | 772 | 59.93 | 137.25 | 0.214 |
| 3 | toolloop | 3/3 | 1200 | 93.15 | 166.47 | 0.423 |
| 4 | struct | 3/3 | 713 | 55.35 | 148.02 | 0.227 |
| 5 | coding | 3/3 | 1200 | 93.15 | 163.72 | 0.172 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: nvidia-smi not available on this machine: no GPU power/memory samples
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
