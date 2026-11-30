# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 11.22 s, aggregate completion 468.55 tok/s, tokens prompt 158415 cached 98340 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.104 | 0.192 | 2.964 | 2.965 | 2.965 |
| queue_s | 12 | 0.051 | 0.045 | 0.076 | 0.077 | 0.077 |
| itl_ms | 5176 | 5.346 | 4.433 | 14.750 | 21.115 | 97.999 |
| tpot_ms | 12 | 5.305 | 5.399 | 6.335 | 6.441 | 6.467 |
| completion_s | 12 | 3.417 | 3.207 | 5.723 | 5.724 | 5.724 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.986

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 136.90 | 192.46 | 0.145 |
| 1 | coding | 3/3 | 1317 | 117.38 | 180.70 | 0.245 |
| 2 | coding | 3/3 | 1315 | 117.21 | 190.80 | 0.193 |
| 3 | coding | 3/3 | 1089 | 97.06 | 192.56 | 0.166 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 7, "gpus": {"0": {"power_w_mean": 387.0285714285714, "power_w_max": 549.03, "memory_used_mib_max": 21546.0, "util_pct_mean": 78.85714285714286, "energy_j_sampled": 4712.459580000001}}, "energy_j_sampled_total": 4712.459580000001, "j_per_completion_token": 0.8964161270686705, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
