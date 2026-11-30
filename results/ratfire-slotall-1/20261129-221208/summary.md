# cell 2x16Ki  mix=homog:coding  (2 agents x 16384 ctx = 32768 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 12.23 s, aggregate completion 227.03 tok/s, tokens prompt 79143 cached 49152 completion 2777

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 2.446 | 0.207 | 6.973 | 6.975 | 6.975 |
| queue_s | 6 | 1.846 | 0.070 | 5.420 | 5.422 | 5.423 |
| itl_ms | 2735 | 3.433 | 0.056 | 10.449 | 14.022 | 424.401 |
| tpot_ms | 6 | 3.374 | 3.272 | 3.991 | 4.165 | 4.208 |
| completion_s | 6 | 4.013 | 2.120 | 8.476 | 8.488 | 8.491 |

fairness (Jain): tok/s over wall 0.996, decode tok/s 0.999, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1478 | 120.83 | 303.34 | 0.238 |
| 1 | coding | 3/3 | 1299 | 106.20 | 285.52 | 0.175 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 4, "gpus": {"0": {"power_w_mean": 149.0275, "power_w_max": 378.17, "memory_used_mib_max": 21022.0, "util_pct_mean": 20.75, "energy_j_sampled": 2117.15581}}, "energy_j_sampled_total": 2117.15581, "j_per_completion_token": 0.7623895606769896, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 4, "contaminated": []}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 9.23 s, aggregate completion 583.81 tok/s, tokens prompt 158469 cached 122880 completion 5388

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.680 | 0.209 | 1.673 | 1.673 | 1.673 |
| queue_s | 12 | 0.051 | 0.045 | 0.076 | 0.076 | 0.076 |
| itl_ms | 5306 | 5.069 | 4.017 | 14.087 | 19.818 | 151.091 |
| tpot_ms | 12 | 5.025 | 4.913 | 5.786 | 6.023 | 6.083 |
| completion_s | 12 | 2.925 | 2.713 | 4.340 | 4.470 | 4.502 |

fairness (Jain): tok/s over wall 0.983, decode tok/s 0.995, prefill tok/s 0.985

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1478 | 160.15 | 203.77 | 0.163 |
| 1 | coding | 3/3 | 1299 | 140.75 | 185.15 | 0.183 |
| 2 | coding | 3/3 | 1536 | 166.43 | 220.49 | 0.229 |
| 3 | coding | 3/3 | 1075 | 116.48 | 186.74 | 0.190 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 6, "gpus": {"0": {"power_w_mean": 383.8766666666667, "power_w_max": 491.82, "memory_used_mib_max": 21510.0, "util_pct_mean": 82.66666666666667, "energy_j_sampled": 3788.5510400000003}}, "energy_j_sampled_total": 3788.5510400000003, "j_per_completion_token": 0.7031460727542688, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 9, "contaminated": []}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
