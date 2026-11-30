# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.97 s, aggregate completion 439.27 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.126 | 0.215 | 3.003 | 3.003 | 3.003 |
| queue_s | 12 | 0.064 | 0.071 | 0.089 | 0.095 | 0.096 |
| itl_ms | 5176 | 5.897 | 5.770 | 13.592 | 18.529 | 164.697 |
| tpot_ms | 12 | 5.868 | 6.011 | 6.704 | 6.738 | 6.747 |
| completion_s | 12 | 3.676 | 3.452 | 5.950 | 5.962 | 5.965 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.993

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 128.35 | 179.43 | 0.229 |
| 1 | coding | 3/3 | 1317 | 110.05 | 166.92 | 0.256 |
| 2 | coding | 3/3 | 1315 | 109.88 | 170.26 | 0.181 |
| 3 | coding | 3/3 | 1089 | 91.00 | 167.56 | 0.201 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 406.0485714285714, "power_w_max": 561.81, "memory_used_mib_max": 21414.0, "util_pct_mean": 90.28571428571429, "energy_j_sampled": 5167.740945}}, "energy_j_sampled_total": 5167.740945, "j_per_completion_token": 0.9830209140194026, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
