# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.48 s, aggregate completion 683.80 tok/s, tokens prompt 178083 cached 98446 completion 9216

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.200 | 0.211 | 3.196 | 3.197 | 3.197 |
| queue_s | 18 | 0.038 | 0.029 | 0.070 | 0.071 | 0.071 |
| itl_ms | 9087 | 6.239 | 3.993 | 17.572 | 38.835 | 323.500 |
| tpot_ms | 18 | 6.168 | 6.192 | 7.839 | 8.113 | 8.182 |
| completion_s | 18 | 4.352 | 3.968 | 6.697 | 7.077 | 7.172 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 113.97 | 156.40 | 0.222 |
| 1 | coding | 3/3 | 1536 | 113.97 | 156.47 | 0.286 |
| 2 | coding | 3/3 | 1536 | 113.97 | 160.89 | 0.239 |
| 3 | coding | 3/3 | 1536 | 113.97 | 171.34 | 0.194 |
| 4 | coding | 3/3 | 1536 | 113.97 | 167.11 | 0.190 |
| 5 | coding | 3/3 | 1536 | 113.97 | 161.69 | 0.199 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 413.58875, "power_w_max": 556.62, "memory_used_mib_max": 20502.0, "util_pct_mean": 80.125, "energy_j_sampled": 5910.638695}}, "energy_j_sampled_total": 5910.638695, "j_per_completion_token": 0.6413453445095486, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
