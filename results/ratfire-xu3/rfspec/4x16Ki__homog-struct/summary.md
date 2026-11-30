# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.56 s, aggregate completion 628.12 tok/s, tokens prompt 5170 cached 429 completion 1610

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.172 | 0.152 | 0.261 | 0.261 | 0.261 |
| queue_s | 12 | 0.020 | 0.019 | 0.025 | 0.026 | 0.026 |
| itl_ms | 1505 | 5.275 | 4.171 | 12.869 | 58.141 | 73.942 |
| tpot_ms | 12 | 5.046 | 5.052 | 5.740 | 5.892 | 5.929 |
| completion_s | 12 | 0.845 | 0.839 | 1.033 | 1.084 | 1.096 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 157.61 | 201.73 | 0.147 |
| 1 | struct | 3/3 | 395 | 154.10 | 189.92 | 0.117 |
| 2 | struct | 3/3 | 409 | 159.56 | 200.16 | 0.169 |
| 3 | struct | 3/3 | 402 | 156.83 | 200.54 | 0.156 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 330.81, "power_w_max": 457.32, "memory_used_mib_max": 21028.0, "util_pct_mean": 71.33333333333333, "energy_j_sampled": 768.6565150000001}}, "energy_j_sampled_total": 768.6565150000001, "j_per_completion_token": 0.4774264068322982, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
