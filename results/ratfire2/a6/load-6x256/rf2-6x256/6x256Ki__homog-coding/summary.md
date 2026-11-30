# cell 6x256Ki  mix=homog:coding  (6 agents x 262144 ctx = 1572864 positions)
requests 6: ok 6, errors 0 {}, cancelled 0 {}
wall 217.58 s, aggregate completion 4.76 tok/s, tokens prompt 1100275 cached 0 completion 1036

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 6 | 76.912 | 73.795 | 87.832 | 91.571 | 92.505 |
| queue_s | 6 | 0.154 | 0.155 | 0.168 | 0.168 | 0.168 |
| itl_ms | 990 | 787.380 | 4.459 | 28.887 | 17798.700 | 77628.136 |
| tpot_ms | 6 | 776.932 | 775.781 | 914.039 | 921.076 | 922.836 |
| completion_s | 6 | 206.858 | 216.759 | 217.490 | 217.543 | 217.557 |

fairness (Jain): tok/s over wall 0.955, decode tok/s 0.971, prefill tok/s 0.994

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 154 | 0.71 | 1.36 | 73.812 |
| 1 | coding | 1/1 | 154 | 0.71 | 1.36 | 73.801 |
| 2 | coding | 1/1 | 256 | 1.18 | 1.77 | 73.787 |
| 3 | coding | 1/1 | 162 | 0.74 | 1.13 | 73.788 |
| 4 | coding | 1/1 | 156 | 0.72 | 1.08 | 73.778 |
| 5 | coding | 1/1 | 154 | 0.71 | 1.23 | 92.505 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 91, "gpus": {"0": {"power_w_mean": 553.0713186813186, "power_w_max": 576.97, "memory_used_mib_max": 30624.0, "util_pct_mean": 94.86813186813187, "energy_j_sampled": 120654.20973500001}}, "energy_j_sampled_total": 120654.20973500001, "j_per_completion_token": 116.46159240830117, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}
note: metrics sampler error (last): TimeoutError: timed out
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
