# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.49 s, aggregate completion 501.19 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.112 | 0.171 | 2.999 | 3.000 | 3.000 |
| queue_s | 12 | 0.059 | 0.071 | 0.083 | 0.083 | 0.084 |
| itl_ms | 5176 | 4.830 | 4.039 | 13.037 | 19.027 | 140.053 |
| tpot_ms | 12 | 4.801 | 4.828 | 5.816 | 5.932 | 5.961 |
| completion_s | 12 | 3.202 | 2.914 | 5.466 | 5.471 | 5.473 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.993

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 146.44 | 213.94 | 0.187 |
| 1 | coding | 3/3 | 1317 | 125.56 | 199.32 | 0.272 |
| 2 | coding | 3/3 | 1315 | 125.37 | 212.00 | 0.154 |
| 3 | coding | 3/3 | 1089 | 103.82 | 211.52 | 0.155 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 405.70166666666665, "power_w_max": 553.9, "memory_used_mib_max": 21564.0, "util_pct_mean": 68.33333333333333, "energy_j_sampled": 4598.250985}}, "energy_j_sampled_total": 4598.250985, "j_per_completion_token": 0.874691075708579, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
