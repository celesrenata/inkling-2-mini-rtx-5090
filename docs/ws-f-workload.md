# WS-F: production workload characterization

Scope: CPU only, read-only. Purpose per ledger Amendment A1 (section 1a): give tests and the canary realistic data. Source is OmniRoute's own PostgreSQL request history on host esnixi. No private content left the host. Everything below is an aggregate; the aggregates are in `results/2026-11-29-workload/report.json` and the derived spec in `results/2026-11-29-workload/spec.json`.

## 1. Where the data lives

| Item | Finding |
|---|---|
| OmniRoute deployment | k8s namespace `omniroute`, 3 replicas of `omniroute`, `DATABASE_DRIVER=postgres`. Connection env is `POSTGRES_*` (user and password from secret `omniroute-postgres`). |
| Database | CloudNativePG cluster `postgresql` (service namespace `postgresql-service`). ClusterIPs are not routable from esnixi; the analyzer reached the LoadBalancer address on port 5432 from esnixi. Every session was `default_transaction_read_only=on`. |
| Schema (from `celesrenata/OmniRoute`, `src/lib/db/migrations`) | `call_logs` (one row per request: timestamp, status, model, requested_model, provider, combo_name, duration, tokens_in/out/cache_read/reasoning, ttft_ms, error_type, session_tag, api_key_id, correlation_id, has_request_body, detail_state). `usage_history` (token and latency per request, 2026-09-15 on). `agentic_conversations` and `conversation_turn_nodes` (per-conversation message tree with `content_hash`, `seq`). `session_model_history`. |
| `session_tag` | Set from `conversationId` (`open-sse/handlers/chatCore.ts:950,1152`), a conversation fingerprint, not an editor window or user. One agent run can create several tags (sub-agent, title and condense calls). |
| Bodies | `call_logs.detail_state='ready'` rows have a JSON artifact under `/app/data/call_logs/<day>/` on the Longhorn volume (2.6 GB, 7 day folders). `request_detail_logs` is empty. `call_logs` has no tool, structured-output or stream columns, so those come from the artifacts. |
| Window analysed | `call_logs` 2026-11-22T07:38Z to 2026-11-29T07:37Z (6.999 days), 30,455 rows. |

## 2. Method and privacy handling

* `tools/inkling2-workload/analyze.py` selects an allow-list of non-content columns, accepts only a single `SELECT`, runs in a read-only session (psycopg if importable, else `psql` with `default_transaction_read_only=on`), and prints counts, percentiles, histograms and categorical counts. Categories with fewer than 5 rows fold into `other`. Session and key identifiers are hashed with a per-run random salt and are never emitted.
* Artifact bodies were streamed (`kubectl exec ... tar c` piped into the analyzer on esnixi) and parsed in memory. Nothing was written to disk except the aggregate report in `~/inkling-workload-private/` (mode 0700) on esnixi.
* The report was copied to the repo after reading it. Strings in it are numbers, model and route names, status codes, error classes, request-body key names, and tool names.
* The workload is rows whose `model` matches `qwen` and is not `connection-test`: 18,618 of 30,455 rows (18,544 `vllm/qwen3.8-27b-nvfp4`, 11 `bedrock/qwen.qwen3-coder-next`, the rest are other Qwen names). `granite-4.2-8b` (4,549 rows, `vllm`) is a separate reader workload and is excluded here.
* Timestamp semantics: `call_logs.timestamp` defaults to write time (`src/lib/usage/callLogs.ts:695`), so it is most likely the completion time. The analyzer computes concurrency both ways. The `timestamp_is_end` figures are primary.

## 3. Results (7 days, Qwen workload, 18,618 requests)

### Volume and mix
* 18,544 of 18,618 requests were requested as `vllm/qwen3.8-27b-nvfp4`. Combos: `pool/tier1/code` 12,245, `hybrid/code` 4,665, `secure/coder` 679, `local/code` 289, no combo 589.
* Requests per day (UTC): 2,918; 4,784; 4,151; 4,450; 784; 1,261; 230; 40 (the last day is partial). Volume fell sharply after 11-25. This report does not know why; treat the window as one busy period of about 4 days plus a quiet tail, not as steady state.
* Outcomes: 2xx 99.49% (18,523), 502 `server_error` 90, 499 5.

### Token distributions
| | mean | p5 | p25 | p50 | p75 | p90 | p99 | max |
|---|---|---|---|---|---|---|---|---|
| input tokens | 57,363 | 4,585 | 46,049 | 57,134 | 68,579 | 89,337 | 118,624 | 173,569 |
| output tokens | 1,879 | 119 | 235 | 516 | 2,007 | 5,669 | 14,854 | 55,686 |

* Input log2 buckets: 32K-64K 10,928; 64K-128K 5,463; 16K-32K 839; 1K-2K 365; 4K-8K 325; `>=128K` 10; zero 158 (errors and cancels).
* Total input / total output tokens: 30.5. Per-request in/out ratio p50 90.9, p90 408, p99 741.
* Output length is bimodal-ish: 4,121 requests in 256-511, 3,967 in 128-255, then a tail (`>=4096`: 2,673 requests). `reasoning` tokens are not reported in these rows (0 rows).
* Observed decode rate (output / (duration - ttft)): p50 237 tok/s (p5 107, p25 197, p75 284, p90 334). This is the deployed Qwen as measured by OmniRoute, not Inkling.
* TTFT p50 4.0 s, p90 10.5 s, p99 13.9 s (17,387 rows have it). Input over TTFT is only a proxy for prefill rate because TTFT includes queueing: p50 12.4K tok/s, p75 62K tok/s.
* Request duration p50 8.3 s, p90 31.8 s, p99 86 s, max 272 s.

### Arrival pattern and bursts
* Mean gap 32.5 s, median 10.3 s, p95 45 s, p99 239 s. Inter-arrival CV 9.5 (Poisson is 1.0), so arrivals are strongly clustered. Per-minute Fano factor 4.87. 56.9% of minutes in the window had no request.
* Max arrivals in a sliding window: 5 in 1 s, 13 in 10 s, 42 in 60 s. Per-minute counts: p50 0, p90 6, p99 13, max 37.
* Parallel bursts: of 17,115 request clusters (same session, or same key when no tag, starting within 2 s of each other), 908 (5.3%) had 2 or more requests; size p50 2, p90 4, p99 10, max 11. 28 clusters had exactly 10 (fan-out of 10 parallel calls from one conversation).
* Hour-of-day (UTC) buckets range from 284 to 1,213 requests (4x) with no single dominant peak hour in this window.

### Concurrency
Time-weighted over the time at least one request was in flight (186,893 s, `timestamp_is_end`):

| | p50 | p90 | p99 | max | time share >=2 | time share >=4 |
|---|---|---|---|---|---|---|
| in-flight requests | 1 | 2 | 4 | 13 | 25.9% | 2.3% |
| distinct sessions (conversations) | 1 | 2 | 3 | 4 | 12.0% | 0.12% |
| distinct API keys | 1 | 1 | 2 | 3 | 3.8% | 0 |

With `timestamp_is_start` (167,781 s busy): in-flight max 10, p99 5; sessions max 5, p99 3; keys max 3. Concurrent agent activity is low: 2 or more simultaneous conversations occurred during 12.0% of busy time and 4 or more during 0.12%. A canary at 4 concurrent sessions is above the observed p99 (3), so it is a stress case, not typical load.

### Sessions and context growth
* `session_tag` is present on 18,555 of 18,618 workload rows; 1,192 distinct tags, 1,291 active sessions after splitting at 30 minutes idle.
* Requests per active session: p50 1, p75 3, p90 14, p95 29, p99 318, max 1,846, mean 14.4. 64.0% of active sessions are single requests. Those are short one-shot calls; the volume is carried by a few long sessions (4,470 conversations in `agentic_conversations` with `last_seen_at` in the window; messages per conversation p50 37, p90 242, p99 2,133).
* Lifetime of active sessions: p50 0 s (single request), p75 19 s, p90 290 s, p95 891 s, p99 6,230 s, max 50,112 s.
* In-session gap between consecutive requests: p25 5.8 s, p50 13.2 s, p75 22.4 s, p90 38 s, p99 567 s.
* Context at request index k within an active session (median / p90 input tokens): k=1 18.0K / 73.4K; k=2 48.3K / 97.1K; k=5-8 47.6K / 102K; k=17-32 53.4K / 98.6K; k=65-128 59.8K / 95.6K; k>=257 58.8K / 82.2K (8,145 requests). Contexts start large and stay in a 45K-100K band: the agent compacts rather than growing to the window limit.
* Consecutive input ratio (next / previous input tokens): p25 0.995, p50 1.004, p75 1.015, p90 1.12, p99 2.05. Share of transitions where input drops below half the previous (reset or compaction): 1.6% of 17,292. New input per turn when growing: p50 643, p75 2,023, p90 12.8K, p99 53.7K tokens.

### Prefix reuse (prefix-cache potential)
Three independent estimates agree that most prompt tokens repeat:
* Observed upstream `tokens_cache_read` (vLLM prefix cache as reported through OmniRoute), 18,459 rows: token-weighted hit rate **62.2%**; per-request hit fraction p25 0.36, p50 0.48, p75 0.95, p90 0.99; 712 rows with zero hit. This is what the deployed Qwen cache achieves with four slots and eviction.
* Proxy: tokens equal to `min(previous input, current input)` of the same session and model, within a TTL: 91.4% (5 min), 91.9% (30 min), 92.3% (unbounded). This assumes the previous prompt is a prefix of the next prompt and ignores block alignment, so it is an upper-bound style figure for an unconstrained cache.
* Message-count share from `conversation_turn_nodes` content hashes, 20,626 request batches: mean 94.0%, median 99.4%, p5 70%.
The gap between 62% observed and about 92% potential is cache capacity and eviction pressure on the deployed engine, not a property of the prompts. An Inkling prefix cache that retains session prefixes between turns has a ceiling near 90% of prompt tokens.

### Tool calls and structured output (artifact subset)
Artifacts exist for 10,000 requests (`detail_state=ready`); 5,159 of them are workload rows with a parseable request body (203 bodies are truncated by OmniRoute and carry only `messageCount`). Shares below describe that subset and may not match the 18,618 total.
* 90.2% of requests offer tools (4,653 of 5,159); `tool_choice` was `auto` on 3,581, absent on 1,578. Tools offered per request: p50 71, max 71. The most often offered definitions are agent tools (`read_file`, `apply_diff`, `execute_command`, `write_to_file`, `search_files`, `list_files`, `update_todo_list`, `attempt_completion`, `switch_mode`, ...) plus tools of a `virtual-cursor` MCP server; the rest of the 71 are outside the top-20 list kept in the report.
* Of 4,634 tool-offering responses with a parseable body, 99.1% contained at least one tool call. Calls per response: p50 1, p90 2, p95 3, p99 4, max 9, mean 1.33; 1,122 responses had 2 or more calls. Finish reason: `tool_calls` 4,591, `stop` 408, `length` 55.
* Most called tools (response counts): `execute_command` 2,909, `read_file` 1,617, `shell` 617, `read` 192, `update_todo_list` 183, `search_files` 139, `apply_diff` 96, `edit` 71, `grep` 69, `read_command_output` 59.
* Messages per request p50 95, p90 175, max 349; `tool`-role messages per request p50 35, p90 78. 808 requests (15.7%) end with a tool result.
* Request flags: `stream` true on 4,730 of 5,159 (91.7%); `parallel_tool_calls` on 3,654; `reasoning_effort="high"` on 3,652, absent on 1,507. Requested `max_tokens`/`max_completion_tokens` (1,356 requests that set it): p50 32,000, p25 8,192, max 64,000.
* **Structured output: 0 of 5,159 requests used `response_format`.** The request-body key list has no `response_format`, `json_schema` or `guided_*` key. In this workload, structured output means tool-call arguments, not a constrained response format. Conclusion limited to the artifact subset.

### Cancellation
* 5 requests with status 499 (0.03%), all with zero input tokens, duration p50 2.6 s, max 11 s. 90 requests ended 502 `server_error`. Cancellation is inferred from status 499 or an error class naming cancel/abort/client; other client disconnects might be logged as 200 with truncated streams, and this data cannot tell.

### Prefill versus decode
Per request, input is 91 times output at the median (30.5 over the whole window by tokens). Prefill is the dominant token volume but mostly served from cache (62% observed). Uncached prompt tokens per request are therefore about 22K at the mean (57.4K x 0.378), against 1.9K output tokens. Decode time still dominates wall time on the deployed engine for long outputs (duration p50 8.3 s against TTFT p50 4.0 s).

## 4. Data limits (do not extrapolate beyond these)
* One week from one deployment, one operator, ~4 busy days. Fano and CV values depend on that operator's agent cadence.
* `session_tag` is a conversation id, not an agent id. Concurrent agents are estimated by distinct conversations and distinct API keys; the number of keys is 3 at most in the overlap sample.
* Tool and structured-output shares come from 5,159 artifacts (28% of workload rows). Artifact selection (`detail_state=ready`) may not be random: it reflects OmniRoute's retention (10,000 retained in total).
* Message-count prefix share is not a token share; the token-share estimates are the cache-read and proxy figures above.
* Decode and prefill rates come from OmniRoute's timings on the deployed Qwen, not Inkling.
* Spec traces use quantile tables from p0 to p99 (the top 1% is dropped). One simulated 24 h trace from the spec has 1,653 requests against 2,660 per day average in the real window: the heavy-tail sessions (p99 318 requests, max 1,846) carry the difference. Add an explicit long-session scenario when the load generator needs the tail.

## 5. Tools

| File | Purpose |
|---|---|
| `tools/inkling2-workload/analyze.py` | Read-only analyzer (`--pg` or `--sqlite`, optional `--artifact-tar`). Aggregates only. |
| `tools/inkling2-workload/make_spec.py` | Report to workload spec JSON; `--trace` expands it to a deterministic request trace (token counts and times, no text). |
| `tools/inkling2-workload/replay_export.py` | Local-only sanitized replay export (section 7). Refuses a non-0700 directory or a git work tree. |
| `tools/inkling2-workload/selftest.py` | Synthetic SQLite DB and artifacts; checks counts, percentiles, concurrency, prefix share, read-only guard, determinism, and that a canary string never reaches the report, spec or replay file. `python3 tools/inkling2-workload/selftest.py` |

Run on esnixi (what was done; no GPU, no service touched):
```
kubectl -n omniroute exec <omniroute pod> -c omniroute -- tar c -C /app/data/call_logs . | \
  python3 analyze.py --pg --since 2026-11-22 --artifact-tar - --out ~/inkling-workload-private/report.json
python3 make_spec.py report.json --out spec.json --trace trace.jsonl --seed 1 --hours 24
```
`tools/inkling2-load/` is not on main yet, so the spec schema is defined here.

## 6. Workload spec schema (`inkling2-workload-spec/1`)

```
{ "schema": "inkling2-workload-spec/1",
  "source": {report_since, window_days, rows_selected, model_regex, artifact_requests_parsed},
  "arrival": { "process": "session_start_poisson_by_utc_hour",
               "session_starts_per_day": float, "hour_weights": [24 floats, sum 1],
               "global_interarrival_quantiles_s_21pt": [...], "global_interarrival_cv": float,
               "parallel_cluster_share": float, "parallel_cluster_size_quantiles": {summary} },
  "session": { "requests_quantiles_21pt", "first_input_tokens_quantiles_21pt",
               "new_input_tokens_per_turn_quantiles_21pt", "context_reset_probability",
               "think_gap_s_quantiles_21pt", "context_curve_by_request_index_p50_p90": {idx: {n,p50,p90}} },
  "request": { "input_tokens_quantiles_21pt", "output_tokens_quantiles_21pt",
               "prefix_share_by_ttl": {ttl_300s, ttl_1800s, ttl_inf},
               "tool_call_count_quantiles_21pt", "tool_call_probability", "tools_offered_quantiles_21pt",
               "structured_output_share", "stream_share", "cancel_share" },
  "unavailable": [names of sections the report could not fill] }
```
A `*_21pt` table has 21 values at percentiles 0, 4.95, ..., 99 (equal steps); draw by inverse CDF with linear interpolation (`make_spec.draw`). `make_spec.make_trace` emits one JSON object per request: `t_s, session, idx, input_tokens, prefix_tokens` (leading tokens shared with the same session's previous request), `output_tokens, tool_calls, structured, cancel`. A load generator turns `input_tokens` into prompt text with the tokenizer under test, reuses the first `prefix_tokens` of the previous prompt verbatim, and sets the output cap to `output_tokens`. `structured_output_share` is 0.0 from this data; a structured-output scenario must be added explicitly rather than inferred from production.

## 7. Isolated replay design

Goal: replay real historical request shapes against a test endpoint (Inkling or a Qwen reference) with no external side effect and no content leaving the host.

1. **Export (local).** `replay_export.py` reads artifacts and writes `replay.jsonl` into a 0700 directory outside any repo (file mode 0600; a keyed-hash secret in the same directory). Per request it keeps roles, message order, tool names and recorded counts. Message text becomes deterministic synthetic words of the same estimated length (characters / 3.5 per token by default; calibrate the divisor from `recorded.input_tokens`). The same source message always maps to the same synthetic text, so prefix sharing between turns is preserved. Tool schemas become empty object schemas; tool-call arguments become `{}`. A trial export of 300 requests on esnixi worked (46 MB, because histories are about 57K tokens per request).
2. **Isolation.** The replay driver runs on esnixi or the Mac and talks only to a test base URL on the LAN (the Inkling candidate, started in a GPU window under the lease). It refuses any other host. It sends nothing to OmniRoute, cloud providers or MCP servers. Tool execution does not exist in this driver: the model's tool-call output is parsed, counted and compared to the recorded call count and names, then discarded. The next request in a session is the recorded one (history comes from the recording with synthetic tool results), not built from the model's reply, so no tool is ever invoked or simulated beyond a canned result.
3. **Timing modes.** (a) closed-loop per session: recorded in-session gaps (p50 13 s) scaled by a factor; (b) open-loop: recorded arrival offsets compressed by a factor to hit a target concurrency (the real p99 is 3 concurrent conversations and 4 in-flight requests); (c) burst: the 28 recorded 10-way fan-outs replayed simultaneously.
4. **Tokenizer fidelity.** Synthetic text length is approximate. Before use, tokenize each synthetic prompt with the target's `/tokenize` and trim or pad to `recorded.input_tokens` (the engine reported value for the original). Keep the padded text a function of the message hash so shared prefixes stay identical.
5. **What it verifies.** Completion rate, TTFT and decode rate per context depth, prefix cache hit rate against the 62% observed baseline and the 92% proxy, admission and OOM events, tool-call emission (count and name match the recording as a plausibility check, not a quality grade), cancellation: replay may cancel at the recorded cancel share (0.03%) and at higher forced rates.
6. **Not committed.** Raw and sanitized per-request files stay local. Structure plus timing can still characterize the user, and token-length vectors of long sessions are close to unique. Only aggregates and the distribution spec are in git.

## 8. Ledger update (apply to `docs/execution-ledger.md`; not edited by this workstream)

* Section 1a, workload realism: record that OmniRoute data is in PostgreSQL (CNPG cluster `postgresql`), that `call_logs` plus `conversation_turn_nodes` plus artifacts under `/app/data/call_logs` give the distributions, and that the first 7-day characterization is in `docs/ws-f-workload.md`.
* New work package: **WS-F-1 DONE 2026-11-29**: analyzer, spec generator, sanitized replay exporter, selftest (10 tests pass on the Mac), aggregates in `results/2026-11-29-workload/`.
* New work package: **WS-F-2 READY (CPU)**: calibrate synthetic prompt lengths against each tokenizer and write the replay driver with the LAN-only guard. Depends on `tools/inkling2-load/` landing.
* P1-3 (equal-semantics protocol), evidence from request logs: Menagerie/OmniRoute sends `stream=true` on 92% of requests, `reasoning_effort="high"` on 71% of requests with a parseable body (absent on 29%), `tool_choice=auto` with about 71 tool definitions, `parallel_tool_calls` on 71%, `max_tokens` 32,000 when set. No request used `response_format`.
* P3 (concurrency) targets from data: sessions in flight p99 3 and max 4-5; in-flight requests p99 4-5 and max 10-13; 10-way parallel fan-out occurs (28 clusters in 7 days). Use 4 concurrent sessions as the qualification level and 10 simultaneous requests as the burst case.
* P4 / canary stage 3: "several independent concurrent agents" should be sized to at most 3 conversations at a time to match real use.
* Capacity input: typical input 46K-69K tokens (p25-p75), p99 119K, max 174K. Contexts above 128K are 0.05% of requests (10 of 18,618). Prefix-cache retention across turns matters more than context length: 92% of prompt tokens are repeated within a session.
* Gate suggestion: report cache-hit rate against 62% (Qwen as deployed) and the 92% ceiling.
