# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.16 s, aggregate completion 471.07 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.093 | 0.172 | 2.962 | 2.963 | 2.963 |
| queue_s | 12 | 0.043 | 0.036 | 0.070 | 0.070 | 0.071 |
| itl_ms | 5176 | 5.314 | 4.412 | 14.310 | 19.852 | 182.998 |
| tpot_ms | 12 | 5.293 | 5.324 | 6.400 | 6.623 | 6.679 |
| completion_s | 12 | 3.393 | 3.196 | 5.681 | 5.696 | 5.700 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.989

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 137.64 | 196.18 | 0.200 |
| 1 | coding | 3/3 | 1317 | 118.01 | 181.77 | 0.153 |
| 2 | coding | 3/3 | 1315 | 117.84 | 191.02 | 0.155 |
| 3 | coding | 3/3 | 1089 | 97.58 | 191.17 | 0.163 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 385.7342857142857, "power_w_max": 539.32, "memory_used_mib_max": 21566.0, "util_pct_mean": 90.57142857142857, "energy_j_sampled": 4583.92257}}, "energy_j_sampled_total": 4583.92257, "j_per_completion_token": 0.8719654879208674, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
