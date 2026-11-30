# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.74 s, aggregate completion 586.92 tok/s, tokens prompt 5170 cached 429 completion 1607

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.186 | 0.188 | 0.271 | 0.271 | 0.271 |
| queue_s | 12 | 0.023 | 0.023 | 0.027 | 0.027 | 0.027 |
| itl_ms | 1502 | 5.560 | 4.352 | 13.222 | 58.071 | 172.724 |
| tpot_ms | 12 | 5.317 | 5.209 | 6.185 | 6.221 | 6.230 |
| completion_s | 12 | 0.893 | 0.889 | 1.034 | 1.121 | 1.143 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.998, prefill tok/s 0.951

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 147.55 | 197.99 | 0.207 |
| 1 | struct | 3/3 | 394 | 143.90 | 193.86 | 0.207 |
| 2 | struct | 3/3 | 407 | 148.65 | 179.33 | 0.108 |
| 3 | struct | 3/3 | 402 | 146.82 | 181.97 | 0.108 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 3, "gpus": {"0": {"power_w_mean": 296.7366666666667, "power_w_max": 411.0, "memory_used_mib_max": 20990.0, "util_pct_mean": 66.33333333333333, "energy_j_sampled": 754.9909}}, "energy_j_sampled_total": 754.9909, "j_per_completion_token": 0.4698138767890479, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
