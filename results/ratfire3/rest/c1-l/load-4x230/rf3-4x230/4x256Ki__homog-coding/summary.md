# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 85.81 s, aggregate completion 18.48 tok/s, tokens prompt 922655 cached 0 completion 1586

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 81.670 | 81.671 | 81.675 | 81.675 | 81.675 |
| queue_s | 4 | 0.170 | 0.165 | 0.193 | 0.197 | 0.198 |
| itl_ms | 1554 | 8.321 | 0.062 | 21.808 | 45.929 | 647.739 |
| tpot_ms | 4 | 8.366 | 7.769 | 10.254 | 10.560 | 10.637 |
| completion_s | 4 | 84.909 | 85.060 | 85.752 | 85.792 | 85.802 |

fairness (Jain): tok/s over wall 0.922, decode tok/s 0.981, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 512 | 5.97 | 123.73 | 81.672 |
| 1 | coding | 1/1 | 281 | 3.27 | 94.01 | 81.671 |
| 2 | coding | 1/1 | 281 | 3.27 | 137.18 | 81.675 |
| 3 | coding | 1/1 | 512 | 5.97 | 134.13 | 81.660 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 41, "gpus": {"0": {"power_w_mean": 554.9687804878049, "power_w_max": 577.59, "memory_used_mib_max": 30199.0, "util_pct_mean": 93.4390243902439, "energy_j_sampled": 48404.59136499999}}, "energy_j_sampled_total": 48404.59136499999, "j_per_completion_token": 30.519918893442618, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 4, "contaminated": []}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
