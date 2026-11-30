# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 0, errors 12 {'server_error:{\'type\': \'server_error\', \'message\': "the engine ended (no exit status), last error in its log: basalt: error: inkling2 experts_gate_up: the experts\' formats or shape; the next request restarts it"}': 3, "server_error:{'type': 'server_error', 'message': 'the engine stopped while this request waited; it was not sent; the next request restarts it'}": 9}, cancelled 0 {}
wall 22.50 s, aggregate completion 0.00 tok/s, tokens prompt 0 cached 0 completion 0

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 0 | - | - | - | - | - |
| queue_s | 0 | - | - | - | - | - |
| itl_ms | 0 | - | - | - | - | - |
| tpot_ms | 0 | - | - | - | - | - |
| completion_s | 0 | - | - | - | - | - |

fairness (Jain): tok/s over wall -, decode tok/s -, prefill tok/s -

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 0/3 | 0 | 0.00 | - | - |
| 1 | struct | 0/3 | 0 | 0.00 | - | - |
| 2 | struct | 0/3 | 0 | 0.00 | - | - |
| 3 | struct | 0/3 | 0 | 0.00 | - | - |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 13, "gpus": {"0": {"power_w_mean": 72.4523076923077, "power_w_max": 99.95, "memory_used_mib_max": 14604.0, "util_pct_mean": 14.615384615384615, "energy_j_sampled": 1942.79043}}, "energy_j_sampled_total": 1942.79043, "j_per_completion_token": null, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
