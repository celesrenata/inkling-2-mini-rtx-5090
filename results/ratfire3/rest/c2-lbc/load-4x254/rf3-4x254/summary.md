# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 98.33 s, aggregate completion 8.33 tok/s, tokens prompt 1016697 cached 0 completion 819

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 94.674 | 94.673 | 94.690 | 94.691 | 94.691 |
| queue_s | 4 | 0.276 | 0.280 | 0.301 | 0.302 | 0.302 |
| itl_ms | 788 | 16.089 | 3.999 | 24.789 | 171.244 | 1822.118 |
| tpot_ms | 4 | 16.482 | 16.561 | 20.544 | 20.783 | 20.843 |
| completion_s | 4 | 97.860 | 97.793 | 98.262 | 98.317 | 98.331 |

fairness (Jain): tok/s over wall 0.941, decode tok/s 0.953, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 256 | 2.60 | 70.06 | 94.691 |
| 1 | coding | 1/1 | 154 | 1.57 | 47.98 | 94.681 |
| 2 | coding | 1/1 | 256 | 2.60 | 83.57 | 94.664 |
| 3 | coding | 1/1 | 153 | 1.56 | 53.06 | 94.658 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 46, "gpus": {"0": {"power_w_mean": 554.4745652173914, "power_w_max": 576.96, "memory_used_mib_max": 30271.0, "util_pct_mean": 93.93478260869566, "energy_j_sampled": 55134.56566499998}}, "energy_j_sampled_total": 55134.56566499998, "j_per_completion_token": 67.31937199633697, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 4, "contaminated": []}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
