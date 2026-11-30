# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.93 s, aggregate completion 481.00 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.093 | 0.197 | 2.929 | 2.930 | 2.930 |
| queue_s | 12 | 0.051 | 0.039 | 0.076 | 0.076 | 0.076 |
| itl_ms | 5176 | 5.183 | 4.411 | 14.266 | 19.219 | 215.382 |
| tpot_ms | 12 | 5.149 | 5.264 | 6.136 | 6.297 | 6.338 |
| completion_s | 12 | 3.335 | 3.117 | 5.617 | 5.630 | 5.633 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 140.54 | 200.09 | 0.194 |
| 1 | coding | 3/3 | 1317 | 120.50 | 185.35 | 0.221 |
| 2 | coding | 3/3 | 1315 | 120.32 | 195.94 | 0.200 |
| 3 | coding | 3/3 | 1089 | 99.64 | 198.77 | 0.193 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 403.7966666666667, "power_w_max": 559.79, "memory_used_mib_max": 21550.0, "util_pct_mean": 95.5, "energy_j_sampled": 4722.29473}}, "energy_j_sampled_total": 4722.29473, "j_per_completion_token": 0.8982869944835457, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
