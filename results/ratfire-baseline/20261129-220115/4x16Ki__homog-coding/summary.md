# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 14.56 s, aggregate completion 370.85 tok/s, tokens prompt 158331 cached 24786 completion 5398

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.478 | 1.123 | 2.838 | 2.839 | 2.840 |
| queue_s | 12 | 0.088 | 0.054 | 0.255 | 0.434 | 0.478 |
| itl_ms | 5308 | 6.665 | 4.203 | 14.007 | 20.104 | 1373.777 |
| tpot_ms | 12 | 6.559 | 6.460 | 10.124 | 10.947 | 11.153 |
| completion_s | 12 | 4.438 | 3.911 | 8.008 | 8.429 | 8.534 |

fairness (Jain): tok/s over wall 0.957, decode tok/s 0.991, prefill tok/s 0.565

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 105.53 | 161.84 | 1.433 |
| 1 | coding | 3/3 | 858 | 58.95 | 158.34 | 0.790 |
| 2 | coding | 3/3 | 1536 | 105.53 | 165.46 | 1.467 |
| 3 | coding | 3/3 | 1468 | 100.85 | 128.77 | 0.183 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 8, "gpus": {"0": {"power_w_mean": 441.1975, "power_w_max": 564.29, "memory_used_mib_max": 21772.0, "util_pct_mean": 74.375, "energy_j_sampled": 6860.08587}}, "energy_j_sampled_total": 6860.08587, "j_per_completion_token": 1.2708569599851798, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
