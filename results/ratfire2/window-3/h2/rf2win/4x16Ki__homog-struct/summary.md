# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.65 s, aggregate completion 610.12 tok/s, tokens prompt 3866 cached 426 completion 1615

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.180 | 0.153 | 0.271 | 0.271 | 0.271 |
| queue_s | 12 | 0.022 | 0.021 | 0.027 | 0.028 | 0.028 |
| itl_ms | 1504 | 5.340 | 3.700 | 13.846 | 60.980 | 160.002 |
| tpot_ms | 12 | 5.045 | 5.128 | 6.108 | 6.150 | 6.161 |
| completion_s | 12 | 0.855 | 0.870 | 1.045 | 1.110 | 1.126 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.975

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 414 | 156.40 | 208.54 | 0.150 |
| 1 | struct | 3/3 | 405 | 153.00 | 184.43 | 0.101 |
| 2 | struct | 3/3 | 410 | 154.89 | 209.40 | 0.186 |
| 3 | struct | 3/3 | 386 | 145.83 | 191.08 | 0.157 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 326.18666666666667, "power_w_max": 462.61, "memory_used_mib_max": 18526.0, "util_pct_mean": 45.0, "energy_j_sampled": 806.1728500000002}}, "energy_j_sampled_total": 806.1728500000002, "j_per_completion_token": 0.49917823529411776, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
