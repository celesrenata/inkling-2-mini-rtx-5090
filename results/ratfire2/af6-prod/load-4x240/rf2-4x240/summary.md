# cell 4x240Ki  mix=homog:coding  (4 agents x 245760 ctx = 983040 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 85.06 s, aggregate completion 18.90 tok/s, tokens prompt 913718 cached 0 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 81.264 | 81.265 | 81.269 | 81.269 | 81.270 |
| queue_s | 4 | 0.419 | 0.417 | 0.442 | 0.444 | 0.445 |
| itl_ms | 1580 | 7.798 | 3.898 | 22.093 | 44.232 | 696.044 |
| tpot_ms | 4 | 8.267 | 8.400 | 10.603 | 10.776 | 10.819 |
| completion_s | 4 | 84.379 | 84.243 | 84.966 | 85.040 | 85.059 |

fairness (Jain): tok/s over wall 0.930, decode tok/s 0.933, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 6.02 | 134.78 | 81.267 |
| 1 | coding | 1/1 | 289 | 3.40 | 106.62 | 81.270 |
| 2 | coding | 1/1 | 512 | 6.02 | 183.43 | 81.263 |
| 3 | coding | 1/1 | 295 | 3.47 | 92.43 | 81.257 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 39, "gpus": {"0": {"power_w_mean": 557.2625641025642, "power_w_max": 578.02, "memory_used_mib_max": 29708.0, "util_pct_mean": 99.64102564102564, "energy_j_sampled": 47907.08179000002}}, "energy_j_sampled_total": 47907.08179000002, "j_per_completion_token": 29.792961312189068, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
