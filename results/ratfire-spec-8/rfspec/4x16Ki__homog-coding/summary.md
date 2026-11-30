# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.00 s, aggregate completion 478.01 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.095 | 0.199 | 2.933 | 2.933 | 2.933 |
| queue_s | 12 | 0.050 | 0.045 | 0.075 | 0.076 | 0.076 |
| itl_ms | 5176 | 5.230 | 4.134 | 14.576 | 19.204 | 184.270 |
| tpot_ms | 12 | 5.205 | 5.255 | 6.197 | 6.311 | 6.340 |
| completion_s | 12 | 3.359 | 3.157 | 5.616 | 5.631 | 5.635 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 139.67 | 199.13 | 0.207 |
| 1 | coding | 3/3 | 1317 | 119.75 | 185.48 | 0.239 |
| 2 | coding | 3/3 | 1315 | 119.57 | 193.91 | 0.191 |
| 3 | coding | 3/3 | 1089 | 99.02 | 193.30 | 0.174 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 382.9142857142857, "power_w_max": 542.09, "memory_used_mib_max": 21524.0, "util_pct_mean": 78.57142857142857, "energy_j_sampled": 4586.272255000001}}, "energy_j_sampled_total": 4586.272255000001, "j_per_completion_token": 0.8724124510176908, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
