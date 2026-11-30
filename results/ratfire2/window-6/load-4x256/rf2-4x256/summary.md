# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 51.02 s, aggregate completion 31.22 tok/s, tokens prompt 628971 cached 0 completion 1593

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 47.965 | 47.965 | 47.973 | 47.973 | 47.973 |
| queue_s | 4 | 0.121 | 0.120 | 0.141 | 0.142 | 0.142 |
| itl_ms | 1562 | 6.407 | 3.655 | 18.761 | 32.175 | 312.140 |
| tpot_ms | 4 | 6.588 | 6.487 | 7.876 | 7.999 | 8.029 |
| completion_s | 4 | 50.477 | 50.479 | 50.962 | 50.998 | 51.007 |

fairness (Jain): tok/s over wall 0.925, decode tok/s 0.977, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 285 | 5.59 | 124.54 | 47.971 |
| 1 | coding | 1/1 | 512 | 10.03 | 186.93 | 47.973 |
| 2 | coding | 1/1 | 284 | 5.57 | 142.72 | 47.959 |
| 3 | coding | 1/1 | 512 | 10.03 | 167.56 | 47.958 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 24, "gpus": {"0": {"power_w_mean": 556.1333333333333, "power_w_max": 576.07, "memory_used_mib_max": 27118.0, "util_pct_mean": 97.75, "energy_j_sampled": 28681.027610000005}}, "energy_j_sampled_total": 28681.027610000005, "j_per_completion_token": 18.00441155681105, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
