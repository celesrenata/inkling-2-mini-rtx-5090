# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.28 s, aggregate completion 466.00 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.106 | 0.206 | 2.962 | 2.963 | 2.963 |
| queue_s | 12 | 0.058 | 0.065 | 0.082 | 0.090 | 0.091 |
| itl_ms | 5176 | 5.412 | 4.731 | 14.112 | 21.775 | 91.478 |
| tpot_ms | 12 | 5.394 | 5.351 | 6.419 | 6.644 | 6.700 |
| completion_s | 12 | 3.448 | 3.234 | 5.696 | 5.703 | 5.705 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.976

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 136.16 | 194.90 | 0.236 |
| 1 | coding | 3/3 | 1317 | 116.74 | 177.97 | 0.153 |
| 2 | coding | 3/3 | 1315 | 116.57 | 187.70 | 0.154 |
| 3 | coding | 3/3 | 1089 | 96.53 | 185.44 | 0.196 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 394.0071428571428, "power_w_max": 541.4, "memory_used_mib_max": 21476.0, "util_pct_mean": 78.14285714285714, "energy_j_sampled": 4788.78806}}, "energy_j_sampled_total": 4788.78806, "j_per_completion_token": 0.9109355259653795, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
