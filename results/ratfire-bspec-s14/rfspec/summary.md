# cell 4x16Ki  mix=homog:coding  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 10.51 s, aggregate completion 500.00 tok/s, tokens prompt 158415 cached 98304 completion 5257

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 1.104 | 0.187 | 2.978 | 2.979 | 2.979 |
| queue_s | 12 | 0.053 | 0.043 | 0.086 | 0.093 | 0.094 |
| itl_ms | 5176 | 4.788 | 0.046 | 13.094 | 25.998 | 653.569 |
| tpot_ms | 12 | 4.749 | 4.863 | 5.772 | 5.947 | 5.990 |
| completion_s | 12 | 3.175 | 2.833 | 5.503 | 5.605 | 5.630 |

fairness (Jain): tok/s over wall 0.986, decode tok/s 0.999, prefill tok/s 0.999

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | coding | 3/3 | 1536 | 146.09 | 212.85 | 0.183 |
| 1 | coding | 3/3 | 1317 | 125.26 | 203.17 | 0.163 |
| 2 | coding | 3/3 | 1315 | 125.07 | 211.64 | 0.191 |
| 3 | coding | 3/3 | 1089 | 103.58 | 217.99 | 0.196 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics

# cell 4x16Ki  mix=homog:struct  (4 agents x 16384 ctx = 65536 positions)
requests 12: ok 12, errors 0 {}, cancelled 0 {}
wall 2.55 s, aggregate completion 629.90 tok/s, tokens prompt 5170 cached 429 completion 1607

| metric | n | mean | p50 | p95 | p99 | max |
|---|---|---|---|---|---|---|
| ttft_s | 12 | 0.188 | 0.191 | 0.273 | 0.273 | 0.273 |
| queue_s | 12 | 0.021 | 0.021 | 0.024 | 0.024 | 0.024 |
| itl_ms | 1502 | 5.150 | 4.299 | 11.922 | 56.142 | 161.524 |
| tpot_ms | 12 | 4.896 | 4.831 | 5.784 | 5.910 | 5.941 |
| completion_s | 12 | 0.840 | 0.837 | 1.008 | 1.094 | 1.116 |

fairness (Jain): tok/s over wall 1.000, decode tok/s 0.999, prefill tok/s 0.971

| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |
|---|---|---|---|---|---|---|
| 0 | struct | 3/3 | 404 | 158.36 | 209.18 | 0.192 |
| 1 | struct | 3/3 | 394 | 154.44 | 210.01 | 0.191 |
| 2 | struct | 3/3 | 407 | 159.53 | 194.36 | 0.099 |
| 3 | struct | 3/3 | 402 | 157.57 | 203.17 | 0.203 |

server metrics: {"requests_running_max": null, "requests_waiting_max": null, "draft_tokens_offered": null, "draft_tokens_accepted": null, "draft_acceptance": null, "prefix_cache_hit_tokens": null, "prefix_cache_query_tokens": null, "prefix_cache_hit_rate": null, "server_ttft_mean_s": null, "server_tpot_mean_s": null, "gpu_memory_used_bytes_max": null, "gpu_power_watts_max": null}
note: queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) and read basalt_requests_waiting from the metrics
