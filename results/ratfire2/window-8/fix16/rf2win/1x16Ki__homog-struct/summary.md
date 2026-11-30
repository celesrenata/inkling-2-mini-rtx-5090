# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.31 s, aggregate completion 321.86 tok/s, tokens prompt 971 cached 111 completion 421

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.071 | 0.070 | 0.072 | 0.072 | 0.072 |
| queue_s | 3 | 0.017 | 0.017 | 0.020 | 0.020 | 0.020 |
| itl_ms | 391 | 2.729 | 0.108 | 8.014 | 14.649 | 16.519 |
| tpot_ms | 3 | 2.618 | 2.608 | 2.702 | 2.710 | 2.712 |
| completion_s | 3 | 0.436 | 0.427 | 0.452 | 0.454 | 0.455 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 421 | 321.86 | 381.88 | 0.070 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 237.32000000000002, "power_w_max": 397.72, "memory_used_mib_max": 20962.0, "util_pct_mean": 50.5, "energy_j_sampled": 315.63560000000007}}, "energy_j_sampled_total": 315.63560000000007, "j_per_completion_token": 0.7497282660332543, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
