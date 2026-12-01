# cell 4x256Ki  mix=homog:coding  (4 agents x 262144 ctx = 1048576 positions)
requests 4: ok 4, errors 0 {}, cancelled 0 {}
wall 258.65 s, aggregate completion 4.69 tok/s, tokens prompt 1032481 cached 0 completion 1213

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 4 | 81.963 | 75.613 | 97.216 | 100.266 | 101.028 |
| queue_s | 4 | 0.163 | 0.153 | 0.189 | 0.193 | 0.195 |
| itl_ms | 1181 | 556.431 | 3.946 | 25.363 | 24943.914 | 80616.709 |
| tpot_ms | 4 | 548.716 | 532.002 | 643.023 | 652.498 | 654.867 |
| completion_s | 4 | 246.262 | 258.284 | 258.602 | 258.643 | 258.653 |

fairness (Jain): tok/s over wall 0.981, decode tok/s 0.984, prefill tok/s 0.987

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 1/1 | 376 | 1.45 | 2.05 | 75.616 |
| 1 | coding | 1/1 | 280 | 1.08 | 1.53 | 75.609 |
| 2 | coding | 1/1 | 283 | 1.09 | 2.10 | 75.596 |
| 3 | coding | 1/1 | 274 | 1.06 | 1.74 | 101.028 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 113, "gpus": {"0": {"power_w_mean": 546.9891150442478, "power_w_max": 580.06, "memory_used_mib_max": 30377.0, "util_pct_mean": 94.30973451327434, "energy_j_sampled": 141273.78678000005}}, "energy_j_sampled_total": 141273.78678000005, "j_per_completion_token": 116.46643592745264, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 2, "contaminated": []}
note: metrics sampler error (last): TimeoutError: timed out
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
