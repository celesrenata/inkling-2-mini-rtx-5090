# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.67 s, aggregate completion 397.06 tok/s, tokens prompt 158241 cached 24722 completion 5825

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.419 | 0.800 | 2.977 | 2.978 | 2.978 |
| queue_s | 12 | 0.060 | 0.069 | 0.076 | 0.078 | 0.078 |
| itl_ms | 5749 | 6.890 | 3.780 | 14.971 | 20.942 | 703.414 |
| tpot_ms | 12 | 6.754 | 7.035 | 9.376 | 9.876 | 10.001 |
| completion_s | 12 | 4.723 | 4.409 | 6.510 | 7.016 | 7.143 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.998, prefill tok/s 0.627

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 104.70 | 136.14 | 0.193 |
| 1 | coding | 3/3 | 1536 | 104.70 | 152.74 | 0.881 |
| 2 | coding | 3/3 | 1305 | 88.95 | 151.50 | 0.802 |
| 3 | coding | 3/3 | 1448 | 98.70 | 148.21 | 0.771 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 424.2, "power_w_max": 558.21, "memory_used_mib_max": 21470.0, "util_pct_mean": 81.0, "energy_j_sampled": 6618.152730000001}}, "energy_j_sampled_total": 6618.152730000001, "j_per_completion_token": 1.1361635587982835, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
