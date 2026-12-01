# cell 6x16Ki  mix=homog:coding  (6 agents x 16384 ctx = 98304 positions)
requests 18: ok 18, errors 0 {}, cancelled 0 {}
wall 13.39 s, aggregate completion 675.64 tok/s, tokens prompt 178797 cached 98349 completion 9044

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 18 | 1.238 | 0.198 | 3.326 | 3.326 | 3.327 |
| queue_s | 18 | 0.032 | 0.028 | 0.042 | 0.060 | 0.065 |
| itl_ms | 8911 | 6.230 | 0.065 | 17.668 | 58.045 | 651.880 |
| tpot_ms | 18 | 6.146 | 6.038 | 7.678 | 8.184 | 8.311 |
| completion_s | 18 | 4.324 | 3.620 | 7.075 | 7.468 | 7.567 |

fairness (Jain): tok/s over wall 0.999, decode tok/s 0.998, prefill tok/s 0.998

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1532 | 114.45 | 172.28 | 0.195 |
| 1 | coding | 3/3 | 1448 | 108.17 | 151.41 | 0.197 |
| 2 | coding | 3/3 | 1456 | 108.77 | 157.28 | 0.191 |
| 3 | coding | 3/3 | 1536 | 114.75 | 172.42 | 0.185 |
| 4 | coding | 3/3 | 1536 | 114.75 | 158.71 | 0.199 |
| 5 | coding | 3/3 | 1536 | 114.75 | 164.13 | 0.241 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}

gpu: {"samples": 5, "gpus": {"0": {"power_w_mean": 350.248, "power_w_max": 540.26, "memory_used_mib_max": 20352.0, "util_pct_mean": 60.2, "energy_j_sampled": 5304.10196}}, "energy_j_sampled_total": 5304.10196, "j_per_completion_token": 0.5864774391862008, "note": "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"}

canary: {"requests_with_foreign_secret": 0, "requests_without_own_code": 15, "contaminated": []}
note: gpu sampler error (last): RuntimeError: nvidia-smi: ssh: connect to host 192.168.133.3 port 22: Operation timed out
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
