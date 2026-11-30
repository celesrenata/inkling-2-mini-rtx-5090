# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.86 s, aggregate completion 562.71 tok/s, tokens prompt 5170 cached 429 completion 1608

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.230 | 0.243 | 0.274 | 0.276 | 0.276 |
| queue_s | 12 | 0.022 | 0.022 | 0.025 | 0.025 | 0.025 |
| itl_ms | 1503 | 5.615 | 0.036 | 11.971 | 37.853 | 648.697 |
| tpot_ms | 12 | 5.362 | 5.264 | 6.162 | 6.215 | 6.229 |
| completion_s | 12 | 0.943 | 0.925 | 1.066 | 1.071 | 1.072 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 1.000, prefill tok/s 0.977

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 141.38 | 186.49 | 0.246 |
| 1 | struct | 3/3 | 395 | 138.23 | 183.53 | 0.241 |
| 2 | struct | 3/3 | 407 | 142.43 | 183.39 | 0.231 |
| 3 | struct | 3/3 | 402 | 140.68 | 193.17 | 0.245 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 308.26, "power_w_max": 415.02, "memory_used_mib_max": 21012.0, "util_pct_mean": 68.0, "energy_j_sampled": 853.9353800000001}}, "energy_j_sampled_total": 853.9353800000001, "j_per_completion_token": 0.53105434079602, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
