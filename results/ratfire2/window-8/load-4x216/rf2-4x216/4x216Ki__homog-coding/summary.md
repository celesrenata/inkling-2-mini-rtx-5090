# cell 4x216Ki  mix=homog:coding  (4 agents x 221184 ctx = 884736 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 42.54 s, aggregate completion 42.90 tok/s, tokens prompt 530880 cached 0 completion 1825

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 38.797 | 38.798 | 38.805 | 38.806 | 38.806 |
| queue_s | 4 | 0.137 | 0.138 | 0.150 | 0.150 | 0.150 |
| itl_ms | 1799 | 6.549 | 3.744 | 17.667 | 24.184 | 782.757 |
| tpot_ms | 4 | 6.767 | 6.826 | 8.830 | 9.046 | 9.100 |
| completion_s | 4 | 41.748 | 41.725 | 42.457 | 42.516 | 42.531 |

fairness (Jain): tok/s over wall 0.957, decode tok/s 0.925, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 12.04 | 231.66 | 38.806 |
| 1 | coding | 1/1 | 512 | 12.04 | 137.00 | 38.801 |
| 2 | coding | 1/1 | 289 | 6.79 | 109.89 | 38.794 |
| 3 | coding | 1/1 | 512 | 12.04 | 157.40 | 38.788 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 21, "gpus": {"0": {"power_w_mean": 551.4923809523809, "power_w_max": 576.06, "memory_used_mib_max": 27596.0, "util_pct_mean": 98.9047619047619, "energy_j_sampled": 23890.499545000002}}, "energy_j_sampled_total": 23890.499545000002, "j_per_completion_token": 13.090684682191782, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
