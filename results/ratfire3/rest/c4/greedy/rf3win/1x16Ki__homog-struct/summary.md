# cell 1x16Ki  mix=homog:struct  (1 agents x 16384 ctx = 16384 positions)
requests 3: ok 3, errors 0 {}, cancelled 0 {}
wall 1.88 s, aggregate completion 237.43 tok/s, tokens prompt 1059 cached 135 completion 447

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 3 | 0.094 | 0.094 | 0.096 | 0.096 | 0.096 |
| queue_s | 3 | 0.016 | 0.015 | 0.020 | 0.020 | 0.021 |
| itl_ms | 417 | 3.769 | 3.763 | 10.132 | 26.920 | 44.157 |
| tpot_ms | 3 | 3.599 | 3.571 | 3.735 | 3.749 | 3.753 |
| completion_s | 3 | 0.627 | 0.617 | 0.680 | 0.686 | 0.687 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 1.000

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 447 | 237.43 | 277.59 | 0.094 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 2, "gpus": {"0": {"power_w_mean": 440.315, "power_w_max": 449.59, "memory_used_mib_max": 19440.0, "util_pct_mean": 96.0, "energy_j_sampled": 837.919445}}, "energy_j_sampled_total": 837.919445, "j_per_completion_token": 1.8745401454138702, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 1, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
