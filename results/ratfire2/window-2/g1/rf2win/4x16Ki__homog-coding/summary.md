# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 13.10 s, aggregate completion 465.45 tok/s, tokens prompt 118617 cached 65573 completion 6097

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.287 | 0.235 | 3.391 | 3.391 | 3.391 |
| queue_s | 12 | 0.043 | 0.030 | 0.072 | 0.073 | 0.073 |
| itl_ms | 6019 | 5.820 | 4.222 | 15.958 | 21.732 | 187.933 |
| tpot_ms | 12 | 5.762 | 5.722 | 7.095 | 7.122 | 7.129 |
| completion_s | 12 | 4.209 | 3.393 | 6.664 | 6.960 | 7.033 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 117.26 | 175.54 | 0.279 |
| 1 | coding | 3/3 | 1536 | 117.26 | 165.83 | 0.238 |
| 2 | coding | 3/3 | 1489 | 113.67 | 181.85 | 0.231 |
| 3 | coding | 3/3 | 1536 | 117.26 | 171.89 | 0.232 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 466.21000000000004, "power_w_max": 572.59, "memory_used_mib_max": 15624.0, "util_pct_mean": 92.57142857142857, "energy_j_sampled": 6488.293885}}, "energy_j_sampled_total": 6488.293885, "j_per_completion_token": 1.0641781015253404, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
