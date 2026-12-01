# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.53 s, aggregate completion 668.55 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.248 | 0.202 | 3.340 | 3.343 | 3.343 |
| queue_s | 18 | 0.032 | 0.030 | 0.043 | 0.062 | 0.067 |
| itl_ms | 8911 | 6.300 | 3.914 | 17.815 | 47.914 | 220.209 |
| tpot_ms | 18 | 6.210 | 6.115 | 7.653 | 8.264 | 8.416 |
| completion_s | 18 | 4.367 | 3.715 | 7.250 | 7.560 | 7.637 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.997, prefill tok/s 0.996

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 113.25 | 171.03 | 0.193 |
| 1 | coding | 3/3 | 1448 | 107.04 | 149.30 | 0.201 |
| 2 | coding | 3/3 | 1456 | 107.63 | 154.84 | 0.192 |
| 3 | coding | 3/3 | 1536 | 113.54 | 171.35 | 0.278 |
| 4 | coding | 3/3 | 1536 | 113.54 | 156.52 | 0.197 |
| 5 | coding | 3/3 | 1536 | 113.54 | 163.06 | 0.237 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 425.8275, "power_w_max": 554.04, "memory_used_mib_max": 20340.0, "util_pct_mean": 82.375, "energy_j_sampled": 6074.547439999999}}, "energy_j_sampled_total": 6074.547439999999, "j_per_completion_token": 0.6716660150375939, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
