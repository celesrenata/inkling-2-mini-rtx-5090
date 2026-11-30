# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.15 s, aggregate completion 501.51 tok/s, tokens prompt 158298 cached 110592 completion 5591

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.907 | 0.204 | 2.353 | 2.354 | 2.354 |
| queue_s | 12 | 0.058 | 0.067 | 0.081 | 0.085 | 0.086 |
| itl_ms | 5507 | 5.657 | 4.286 | 15.955 | 22.319 | 99.984 |
| tpot_ms | 12 | 5.566 | 5.593 | 6.540 | 6.721 | 6.766 |
| completion_s | 12 | 3.506 | 3.334 | 5.525 | 5.752 | 5.808 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.999, prefill tok/s 0.997

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1427 | 128.00 | 176.86 | 0.189 |
| 1 | coding | 3/3 | 1536 | 137.78 | 181.95 | 0.210 |
| 2 | coding | 3/3 | 1313 | 117.77 | 184.56 | 0.202 |
| 3 | coding | 3/3 | 1315 | 117.95 | 172.25 | 0.207 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 426.46714285714285, "power_w_max": 564.22, "memory_used_mib_max": 21558.0, "util_pct_mean": 77.42857142857143, "energy_j_sampled": 5102.63964}}, "energy_j_sampled_total": 5102.63964, "j_per_completion_token": 0.9126524128062959, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
