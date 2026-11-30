# cell 1x16Ki  mix=homog:coding  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 4.91 s, aggregate completion 290.68 tok/s, tokens prompt 39462 cached 24576 completion 1427

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.333 | 0.114 | 0.709 | 0.762 | 0.775 |
| queue_s | 3 | 0.036 | 0.036 | 0.038 | 0.039 | 0.039 |
| itl_ms | 1407 | 2.776 | 0.064 | 8.144 | 13.917 | 38.221 |
| tpot_ms | 3 | 2.726 | 2.800 | 2.884 | 2.892 | 2.894 |
| completion_s | 3 | 1.636 | 1.592 | 2.145 | 2.194 | 2.206 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1427 | 290.68 | 364.34 | 0.114 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 347.1125, "power_w_max": 435.23, "memory_used_mib_max": 20842.0, "util_pct_mean": 56.0, "energy_j_sampled": 1785.6246350000001}}, "energy_j_sampled_total": 1785.6246350000001, "j_per_completion_token": 1.2513136895585144, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
