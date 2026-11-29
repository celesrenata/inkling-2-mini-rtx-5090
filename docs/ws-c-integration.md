# Workstream C: OmniRoute, Menagerie, harness, Nix review

Phase II, Project Inkling. Static surveys plus a CPU-only harness selftest. No model was served, no GPU was used, and no benchmark or latency numbers were measured for this document. Each part below keeps the original file:line citations from its source report.

Parts:
1. OmniRoute inspection (P6-1); patch at `docs/ws-c-omniroute-inkling.patch`
2. Menagerie survey (P5-1)
3. Agentic harness (P5-2)
4. Nix module review (P6-3)
5. Ledger update for the orchestrator

# Part 1. OmniRoute (P6-1)
The proposed provider-profile patch is `docs/ws-c-omniroute-inkling.patch` (copy of `omniroute-inkling.patch`, 157 lines). It applies to the OmniRoute branch `inkling-provider-profile` (base `release/v3.8.52`, `1f4b0638b`). Section 3 is the gap list.


Scope: read of `/tmp/inkling-ws-c/OmniRoute` (branch `inkling-provider-profile`, based on `release/v3.8.52` at `1f4b0638b`; the clone has no `main`). CPU only, nothing pushed, `docs/execution-ledger.md` not touched. No live OmniRoute DB or running instance was inspected, so anything that lives in the deployed database (the `vllm` connection, its synced model rows, context overrides) is **unverified**.

Paths are relative to the OmniRoute clone unless prefixed `qwen:` (`~/sources/celesrenata/qwen3-27b-5090`) or `basalt:` (`inkling-2-mini-rtx-5090/tools/inkling2-quality/corpus/basalt`). Line numbers are for the commit before my patch, except the rows marked "(patched)".

### 1. Deployed endpoint facts used

| Fact | Source |
|---|---|
| Qwen: `qwen27b.service`, `frontend/server.py` on 127.0.0.1:8010, served name `qwen3.8-27b-nvfp4`, `MAX_SEQS=4`, `MAX_TOKENS=262144`, `MAX_TOKENS_FIT=1` | `inkling docs/execution-ledger.md:13` (not re-verified on the host) |
| Qwen `/v1/models` reports `max_model_len` = engine capacity, which `MAX_TOKENS_FIT` may lower to what VRAM fits | `qwen:frontend/server.py:609-611`, `:753` |
| Qwen context overflow is HTTP 400 with an OpenAI-style message | `qwen:frontend/server.py:658-662` |
| Qwen engine loss gives 503 `overloaded_error`; `/health` 503 while loading | `qwen:frontend/server.py:345-346`, `:735-742` |
| Basalt (Inkling server) `/v1/models` reports the window as `meta.n_ctx`, not `max_model_len` | `basalt:serve/service.py:86-95` |
| Basalt `/health` reports `max_context`; `/status`, `/v1/status`, `/slots`, `/metrics` expose busy/queued state | `basalt:serve/handler.py:485-505` |
| Basalt context overflow is a 400 `invalid_request_error` on chat, with code `context_length_exceeded` only on `/v1/responses` | `basalt:serve/handler.py:695-699`, `:926-938` |
| Basalt `--max-context` is 1024 to the pack's context length, default 8192 | `inkling docs/model-contract.md` section 5 (`model.cpp:29,427-429`) |
| Basalt `fit_max_tokens` clamps the output cap instead of returning 400 (when enabled) | `basalt:serve/service.py:112` |
| Inkling port is not decided; `services.inkling2-rtx.port` defaults to 0 | `inkling docs/integration.md`, `nix/module.nix:36-39,62` |

### 2. How OmniRoute handles this today

- **Qwen is reached as the generic local `vllm` provider.** `vllm` is a `LOCAL_PROVIDERS` entry with `passthroughModels: true` and no registry entry, so there is no static model row or window (`src/shared/constants/providers/local.ts:63-75`, executor URL case at `open-sse/executors/default.ts:388-400`). Its window can only come from discovery, an override, or a default.
- **Window resolution chain** (request time): env override, then `getModelContextLimit` (persisted override, authoritative spec, models.dev, registry model, static spec: `src/lib/modelCapabilities.ts:858-871`, `:1159-1181`), then registry `defaultContextLength`, then name hints, then 128000 flagged `specific:false` (`open-sse/services/contextManager.ts:405-444`).
- **Discovery** already reads vLLM's `max_model_len` into `inputTokenLimit` (`src/lib/providerModels/modelDiscovery.ts:614-626`, test `tests/unit/vllm-max-model-len-12858.test.ts`). A reconciler copies discovered windows into `auto:discovery` overrides at startup, every 24 h, and debounced after synced writes (`src/lib/contextWindowResolver.ts:1-60`, `src/lib/db/models/syncedAvailableModelPersistence.ts:10-19`).
- **Pre-flight gate** rejects with HTTP 400 when the estimated input exceeds the resolved window (`open-sse/handlers/chatCore.ts:2347-2375`).
- **Streaming**: for the default executor OmniRoute forces `stream_options.include_usage=true` unless the connection sets `disableStreamOptions` (`open-sse/executors/default.ts:925-950`). Client abort is wired into the stream pipeline (`open-sse/utils/streamHandler.ts:438-457`, `open-sse/handlers/chatCore.ts:3212`).
- **Admission and queueing** is OmniRoute-local (global weighted controller, per-connection semaphore and request queue), not driven by upstream state (`open-sse/services/admission/*`, `open-sse/handlers/chatCore.ts:3316-3326`).
- **Session identity**: `x-session-id`, `x_session_id`, `x-omniroute-session`, `session-id` become an `ext:` id truncated to 64 chars (`open-sse/services/sessionManager.ts:332-347`). Combos have session stickiness (`open-sse/services/combo/sessionStickiness.ts`, not read in detail).
- **Compression is off by default** (`open-sse/services/compression/types.ts:428-431`), so no silent prompt shrinking in the default config.
- **Response headers** that exist: provider, model, request id, tokens in/out, fallback attempts, emergency fallback (`src/shared/constants/headers.ts:1-21`, `src/sse/handlers/emergencyFallbackHeader.ts:1-45`).

### 3. Gap list against the mission

Severity: **H** breaks a mission requirement as soon as Inkling is routed; **M** degrades observability or admission; **L** cosmetic or already mitigated.

| # | Sev | Gap | Evidence (file:line) | In patch? |
|---|---|---|---|---|
| 1 | H | Basalt reports its window as `meta.n_ctx`; discovery reads none of its field names, so Inkling syncs with no window | `src/lib/providerModels/modelDiscovery.ts:624-626` (before patch) vs `basalt:serve/service.py:92` | Yes (`:630` patched) |
| 2 | H | A model with no known window resolves to a generic 128000 (`specific:false`), larger than Basalt's 8192 default, so a 100K prompt passes the pre-flight and fails upstream with an unmapped 400 | `open-sse/services/contextManager.ts:444`; gate `open-sse/handlers/chatCore.ts:2347` | No. Needs a decision (Q1) |
| 3 | H | No notion of a qualified deployment profile. Nothing stops an operator or the models.dev/spec chain from advertising 1M for an Inkling model id; the only guard is "no window declared" | `src/lib/modelCapabilities.ts:858-871`; `local.ts` entry added with no `contextLength` | Partly: profile declares no window; qualification is not enforced |
| 4 | H | Output tokens are silently reduced: the budget step clamps `max_tokens` to the remaining window with no signal to the client | `open-sse/handlers/chatCore/outputTokenBudget.ts:63`, `:176-213`; call `open-sse/handlers/chatCore.ts:2347` | No. Behavior change (Q2) |
| 5 | H | Fallback is observable only as final `X-OmniRoute-Provider/Model` plus an attempt count. There is no "fell back from X to Y, reason Z, precision/quality level" signal, and no rule that a fallback may not change quantization or KV precision. Only the budget emergency fallback has a `from=..; to=..` header | `src/shared/constants/headers.ts:1-21`; `src/sse/handlers/emergencyFallbackHeader.ts:9-30`; `open-sse/handlers/chatCore/streamingResponseHeaders.ts:22,42` | No |
| 6 | M | Context overflow from the engine is not classified: Basalt chat returns plain 400 `invalid_request_error`; Qwen returns a 400 text message. OmniRoute does not map either to `context_length_exceeded`, so agents cannot tell it from a malformed request | `basalt:serve/handler.py:695-699`; `qwen:frontend/server.py:658-662` (OmniRoute classifier not located; unverified) | No |
| 7 | M | Admission failures use generic codes: oversized is 503 `admission_oversized` with no Retry-After; queue full and deadline are 503 with `Retry-After: 1` and no queue depth, KV pressure, or active-agent count in body or headers | `open-sse/services/admission/runtime.ts:212-240`, `:266-275` | No |
| 8 | M | Upstream capacity is never read. No reference to Basalt `/status`, `/v1/status`, `/slots`, `/metrics`, `/health` `max_context`, or Qwen `/metrics`/`/health` in the routing code (grep over `open-sse` and `src`). Queue depth, KV capacity, active agents, quality level cannot influence routing or be reported | grep result, no hits outside this patch | No |
| 9 | M | Routing by requested context exists but only as a combo filter on estimated input plus requested output, and only when a window is known. Unknown windows are kept or dropped by `contextFilterMode`, with a fail-open that restores unknowns | `open-sse/services/combo/comboStructure.ts:526-537`, `:665`; `open-sse/services/combo/contextRequirements.ts:1-40` | No |
| 10 | M | Per-connection concurrency is separate from engine slots. Ledger records OmniRoute concurrency 3 for `vllm` vs `MAX_SEQS=4`; impact unverified. No mapping of Basalt's slot count | `inkling docs/architecture-decisions.md:47`; semaphore `open-sse/handlers/chatCore.ts:3316-3326` | No |
| 11 | M | Window refresh is delayed: reconcile runs at startup, every 24 h, and debounced after synced writes. A Basalt restart with a different `--max-context` can leave a stale override. A stale `vllm/qwen3.8-27b-nvfp4` context entry is already reported by the ledger (DB not inspected) | `src/lib/contextWindowResolver.ts:121-132`; `src/lib/db/models/syncedAvailableModelPersistence.ts:10-19` | No |
| 12 | M | Tool-calling capability for a passthrough model with no row falls to an optimistic `true` (name-pattern blocklist only), so OmniRoute advertises tools for Inkling without evidence | `src/lib/modelCapabilities.ts:249-258`, `:935` | No (unverified against actual Inkling tool support) |
| 13 | M | `stream_options.include_usage` is injected for the default executor. Whether Basalt honors it on chat completions was not checked | `open-sse/executors/default.ts:925-950` | No |
| 14 | L | Cancellation reaches the stream pipeline and an `AbortController`, with a disconnect grace period (#9653). Whether the upstream socket close makes Basalt/Qwen free the slot was not tested | `open-sse/utils/streamHandler.ts:438-457`; `open-sse/config/constants.ts:20-29` | No |
| 15 | L | `/v1/models` catalog advertises 128000 for virtual combos with no window | `src/app/api/v1/models/catalog.ts:900` | No |
| 16 | L | Session identity is accepted via headers and truncated to 64 chars; no field ties a session to an engine slot or KV prefix, and no header returns the engine-side session | `open-sse/services/sessionManager.ts:332-347` | No |
| 17 | L | Compression defaults off, so no silent prompt reduction by default. It can be enabled per request or per combo; keep it off for Inkling | `open-sse/services/compression/types.ts:428-431`; `open-sse/handlers/chatCore.ts:1677` | n/a |

### 4. Patch summary

File: `.agents/tasks/integration-survey/omniroute-inkling.patch` (one commit, `format-patch release/v3.8.52..inkling-provider-profile`, 157 lines). Commit `77773cbeb` on local branch `inkling-provider-profile`.

| File | Change |
|---|---|
| `src/shared/constants/providers/local.ts` | New `inkling` entry in `LOCAL_PROVIDERS`: passthrough models, API key optional, no `contextLength`. `localDefault` is `http://127.0.0.1:18080/v1`, a **placeholder** (the 18080 comes from the repo's `nix/checks.nix` fixture, not a decision). The connection's base URL must override it. |
| `src/shared/constants/providers.ts` | `inkling` added to `SELF_HOSTED_CHAT_PROVIDER_IDS` (upstream-429 breaker hints default off, as for `vllm`) |
| `open-sse/executors/default.ts` | `inkling` added to the local-provider URL case next to `vllm` |
| `src/lib/providerModels/modelDiscovery.ts` | Window candidates now include `meta.n_ctx`, after `max_model_len`. `meta.n_ctx_train` is deliberately not read, so a training window cannot be advertised as the loaded one |
| `tests/unit/inkling-provider-profile.test.ts` | 6 tests: profile flags and no declared window, 429 hint default, `meta.n_ctx` mapped, `n_ctx_train` ignored, `max_model_len` precedence, non-positive/non-numeric ignored |

Effect: with an `inkling` connection, discovery picks up Basalt's real `--max-context` (default 8192), the existing reconciler turns it into an `auto:discovery` override, and the pre-flight gate then enforces it. Nothing in the patch can advertise 1M.

### 5. Testing

Ran once, after `npm ci --ignore-scripts` in the clone:

```
DISABLE_SQLITE_AUTO_BACKUP=true node --import tsx/esm --import ./open-sse/utils/setupPolyfill.ts \
  --import ./tests/_setup/isolateDataDir.ts --test --test-force-exit \
  tests/unit/inkling-provider-profile.test.ts tests/unit/vllm-max-model-len-12858.test.ts \
  tests/unit/provider-hints.test.ts tests/unit/providers-constants-split.test.ts \
  tests/unit/providers-page-utils.test.ts tests/unit/ollama-local-provider.test.ts \
  tests/unit/providers-route-managed-catalog.test.ts
```

Result: 57 pass, 0 fail. **Not run**: the full `npm run test:unit`, lint, `typecheck:core`, build, `check:docs-all`, and any live request. Provider docs (`docs/reference/PROVIDER_REFERENCE.md`, i18n) were not updated; a docs check may flag the new provider. Nothing was tested against a live Basalt or the deployed Qwen.

### 6. Open questions

1. **Unknown window (gap 2).** Should an `inkling` model with no discovered or overridden window be rejected at pre-flight (admission failure) instead of falling to 128000? That changes behavior for every local passthrough provider unless scoped to `inkling`. I did not do it.
2. **Output clamp (gap 4).** Should Inkling requests get a 400 or a visible signal (header or `finish_reason`) when `max_tokens` exceeds the remaining window, instead of a silent clamp? Basalt's own `fit_max_tokens` has the same question.
3. **Fallback contract (gap 5).** What counts as an acceptable fallback target for Inkling traffic (Qwen at 262144 max, or only another Inkling profile), and which header should carry from/to, reason, and quality level? Needs the Menagerie session semantics (P5-1).
4. **Port and base URL.** The profile's `localDefault` is a placeholder until the port is chosen (ledger: not decided).
5. **Qualified profile.** No Inkling deployment profile is qualified, so the patch declares no window. Which context value should an operator pin once a profile is qualified (manual override via `model_context_overrides`)?
6. **Live state.** What do the deployed OmniRoute DB's `vllm` connection, synced rows, and context overrides actually contain (stale entry, concurrency 3)? Needs host access.
7. **Tool calls and usage.** Does Basalt chat honor `stream_options.include_usage` and emit OpenAI-shaped `tool_calls` deltas? Not checked here; belongs to the Inkling API-compat survey.

# Part 2. Menagerie (P5-1)


Clone inspected: `/tmp/inkling-ws-c/menagerie`, HEAD `6a022be948186c0f76c11971b1942f67f9414582` (`rollup updates`). Read-only static inspection. Nothing was built, installed or run, and no measurements were taken. All paths below are relative to the clone. Behavior claims come from reading the code, not from executing it.

### 1. What Menagerie is

Menagerie is a VS Code extension (a fork of Zoo Code, which forked Roo Code) with an OmniRoute-oriented orchestrator (`README.md:8-12`). It is a TypeScript pnpm monorepo of about 7.8k commits. The agent loop is `src/core/task/Task.ts` (6618 lines). Most of the code is tied to the extension host: `ClineProvider`, webview, `vscode` APIs.

There is no evaluation harness in this clone. `packages/` contains build, cloud, config-*, core, fleet, ipc, telemetry, types and vscode-shim, with no `evals` package. A mode pack references an `evals-context` skill (`nix/modes/repo/roo/skills/evals-context/SKILL.md`), but the package it describes is absent here. `docs/performance/*` holds Granite reader and lift benchmarks for Menagerie's own work, not a model-evaluation framework.

### 2. Workflow and orchestration

#### 2.1 Main loop (single agent)

- `Task.startTask` (`Task.ts:2625`) calls `initiateTaskLoop` (`Task.ts:3490`), which calls `recursivelyMakeClineRequests` (`Task.ts:3528`).
- The loop is an explicit stack, not real recursion (`Task.ts:3539`). Each iteration builds the environment details and the tool array, then calls `attemptApiRequest`. It streams the response and dispatches tool calls through `presentAssistantMessage` (`src/core/assistant-message/presentAssistantMessage.ts`). Tool results go back as the next user message.
- Completion is the `attempt_completion` tool (schema at `src/core/prompts/tools/native-tools/attempt_completion.ts:15-33`, one required string field `result`). There is no max-turn limit. The only budget gates are `allowedMaxRequests` and `allowedMaxCost` in `src/core/auto-approval/AutoApprovalHandler.ts:54,102`, and both are user settings, off by default (`|| Infinity`).
- A turn with no tool call gets the `noToolsUsed` reprompt (`src/core/prompts/responses.ts:42-54`). It counts toward the mistake limit only from the second consecutive miss (`Task.ts:4714-4753`).

#### 2.2 Parallel and background workers

- `parallel_tasks` fans out 1 to 12 workers (`src/core/prompts/tools/native-tools/parallel_tasks.ts`, `maxItems: 12`). Each runs a full Task in its own git worktree copied from the working tree. Implementation: `src/core/task/runParallelTasks.ts` (1027 lines), `ParallelTaskWorkspace.ts`, `BoundedElasticScheduler.ts`, `InferenceLeasePool.ts`. It requires a git repo with HEAD, and results come back as patches that the parent applies (tool description in `parallel_tasks.ts`).
- With `background: true` the call returns immediately and results arrive on a later turn. `background_tasks` checks status, steers, cancels or waits (`README.md:23-25`, `src/core/tools/BackgroundTasksTool.ts`).
- Workers return a structured `WorkerResult`: status `completed|failed|blocked`, summary, findings, evidence, changes, tests, blockers, artifacts (`packages/types/src/model.ts:129-152`). `src/core/task/normalizeWorkerResult.ts` normalizes it.

#### 2.3 Audit and rework loop

`src/core/task/auditLoop.ts` is a dependency-injected state machine with no VS Code imports. The sequence is verify, then gate, then rework up to `MAX_REWORK_ROUNDS = 2` (`auditLoop.ts:29`), then escalate. A pass only comes from `gateParentOutcome` plus a completed verifier result (`auditLoop.ts:23-26,180-229`; gate in `verificationGate.ts:171`). The verifier runs in a read-only mode named `project-reader` (`auditLoop.ts:139`). If that mode is missing, the audit is skipped with a warning (`auditLoop.ts:141-142`). The verifier is told to judge the workspace, not the worker's claims (`auditLoop.ts:153-161`).

#### 2.4 Other orchestration pieces

- Tenacity: `src/core/task/tenacity.ts:1-58` raises give-up thresholds for four kinds (no_tool_use, loop_detector, context_recovery, output_token_limit). It never lowers them (`tenacityExtraRetries`, `tenacity.ts:43-52`). Default `DEFAULT_TENACITY_MAX_TRIES = 10` (`packages/types/src/global-settings.ts:262`). "Unlimited" is honored only when the model is locked to OmniRoute `pool/tier1/*` (`tenacity.ts:27-37`).
- Loop detection: `src/core/tools/ProgressAwareLoopDetector.ts` (1092 lines) hashes tool name and normalized args (`:11-27`). It also tracks cursor progress for repeated reads, and tool-less turns (`Task.ts:4720`).
- Question suppression: `src/core/questions/` and `docs/architecture/question-memory.md` answer `ask_followup_question` from prior answers or docs before asking a user. A harness probably wants this off or stubbed.
- Task lifecycle is a reducer model with a model checker (`AGENTS.md` "Task Lifecycle Changes", `docs/architecture/task-lifecycle-model.md`, script `pnpm lifecycle:model-check`).

### 3. Tool schema

- Tools are OpenAI function-calling definitions, `OpenAI.Chat.ChatCompletionTool`, one file per tool in `src/core/prompts/tools/native-tools/`. Most use `strict: true` and `additionalProperties: false`. See `attempt_completion.ts:17-32`.
- The tool set includes read_file, write_to_file, apply_diff, apply_patch, edit, edit_file, search_replace, search_files, list_files, execute_command, read_command_output, codebase_search, ask_followup_question, attempt_completion, new_task, parallel_tasks, background_tasks, switch_mode, update_todo_list, skill, run_slash_command, generate_image, access_mcp_resource, and dynamic `mcp--*` tools.
- `read_file` takes a `path` array (up to 8 files) and has slice and indentation modes (`read_file.ts:96-122`). Line limits: 2000 per file, 2400 aggregate for batches (`read_file.ts:39,42`). Models used to the usual single-path shape need prompting for this.
- The tool array is built per request by `buildNativeToolsArrayWithRestrictions` (`src/core/task/build-tools.ts:88-190`). It filters by mode groups, experiments, disabled tools and model info. It also pulls in MCP tools and custom tools (`build-tools.ts:152-163`).
- Parsing: `src/core/assistant-message/NativeToolCallParser.ts` uses partial-json to read streamed arguments. Unknown tools and mode-disallowed tools produce tool errors, not crashes (`presentAssistantMessage.ts:921-968`, `validateToolUse.ts`).
- The request-side metadata is `tool_choice`, `parallelToolCalls` and optional `allowedFunctionNames` (`Task.ts:5960-5983`). `tool_choice` is `"auto"` except when `forceParallelTasks` forces a named function (`Task.ts:5980`).

### 4. How Menagerie calls the model

Path: `Task.attemptApiRequest` (`Task.ts:5613`) builds the `metadata` object (`Task.ts:5966-5986`) and calls `this.api.createMessage(systemPrompt, history, metadata)` (`Task.ts:6002`). The handler for OmniRoute and any OpenAI-compatible server is `src/api/providers/openai.ts` (`OpenAiHandler`).

- Client: the official `openai` SDK with `baseURL = openAiBaseUrl`, `apiKey` (placeholder when absent), `defaultHeaders`, `timeout` (`openai.ts:53-92`).
- Request: `chat.completions.create` with `stream: true`, `stream_options: {include_usage: true}`, `tools`, `tool_choice`, `parallel_tool_calls` (default `true`), and `max_completion_tokens` only when configured (`openai.ts:119-197,603-623`). `temperature` is sent only if the user set it (`openai.ts:172-181`). Extra body fields come from `openAiExtraBody` (`openai.ts:55,579`). A non-streaming path exists too (`openAiStreamingEnabled`, `openai.ts:119`).
- OmniRoute is not a separate provider. It is the openai provider with `openAiIsOmniRoute: true` (`src/api/providers/omniroute.ts:134-136`). This enables:
  - the `X-OmniRoute-Tier: 1..5` header (`omniroute.ts:28,38-46`);
  - model-id rewriting `hybrid/<role>` to `pool/tierN/<role>` (`omniroute.ts:124-132`);
  - the capability-lane name sent on the OpenAI `user` field (`openai.ts:633-648`);
  - route-aware context window (`omniroute.ts:362`).
- Output stream events: `reasoning`, `text`, `tool_call_partial`, `tool_call_end`, `usage` (`openai.ts:197-235,535-575`). Reasoning comes from `reasoning_content`-style deltas plus `<think>`/`<thought>` tags (`TagMatcher`, `openai.ts:~215`).
- The `tool_choice` and `parallel_tool_calls` fields go to the server as sent. Whether the target server honors them is not checked here.

### 5. Retry and recovery behavior

| Layer | Behavior | Evidence |
|---|---|---|
| First-chunk timeout | Aborts after `apiRequestTimeout`, default 1800 s, max 3600 s. Treated as a normal first-chunk failure. | `timeout-config.ts:11-26`, `Task.ts:6031-6036`, `streamIdleTimeout.ts:31-72` |
| Between-chunk idle | Default 1800 s, 0 disables. | `timeout-config.ts:37-54`, `Task.ts:3834` |
| First-chunk API error | Exponential backoff, `base = requestDelaySeconds || 5`, doubling per attempt, capped at 600 s. A 429 `RetryInfo` delay overrides it. Auto-retries only when auto-approval is on or the task is a parallel worker. Otherwise it asks the user (`api_req_failed`). | `Task.ts:6192-6210,6118-6150,174` |
| Backoff UX | One `say("api_req_retry_delayed")` per second during the wait. A headless harness gets a stream of status messages. | `Task.ts:6232-6240` |
| Mid-stream failure | Re-pushes the same request with `retryAttempt+1` and backs off. Output-token-limit is not auto-retried except for workers under Tenacity. | `Task.ts:4300-4380` |
| Context overflow | Up to `MAX_CONTEXT_WINDOW_RETRIES = 3` (or more under Tenacity), with truncation or condensing between attempts. A terminal error fails the worker or throws. | `Task.ts:215,6063-6113` |
| Forced condense | After every 25 consecutive failed attempts. | `Task.ts:218,6059` |
| Worker cap | `PARALLEL_WORKER_MAX_API_RETRIES = 8`, raised to `max(8, tries)` by Tenacity. | `Task.ts:220,3214-3228` |
| Consecutive mistakes | `DEFAULT_CONSECUTIVE_MISTAKE_LIMIT = 3` (types package), CLI default is 10. At the limit: asks the user, or fails the worker. | `provider-settings.ts:55`, `apps/cli/README.md` options table, `Task.ts:3559-3598` |
| Rate limit | Optional `rateLimitSeconds` pacing before each request. | `Task.ts:5586-5611` |

Retry is therefore hidden inside the agent and keyed to settings, not to error classes. An evaluation harness that wants to count raw model failures, or to bound wall time per task, cannot read them from the tool result. It must hook events or telemetry.

### 6. Headless entry points

- `apps/cli` (`@roo-code/cli`) runs the real extension bundle in Node through `@roo-code/vscode-shim` (`apps/cli/README.md` "How It Works"). Flags include `--print`, `--output-format text|json|stream-json`, `--stdin-prompt-stream`, `--ephemeral`, `--workspace`, `--mode`, `--consecutive-mistake-limit`, `--oneshot`.
- `stream-json` emits NDJSON events of type system, control, queue, assistant, user, tool_use, tool_result, thinking, error, result (`packages/types/src/cli.ts:83-94`). The stdin protocol takes `start|message|cancel|ping|shutdown` commands, each with a `requestId` (`stdin-stream.ts:30,52-62`).
- The README says the CLI is inherited from upstream, "not currently shipped or released from this repository" (`apps/cli/README.md:5-9`). Its supported providers are anthropic, openai-native, gemini, openrouter and vercel-ai-gateway (`apps/cli/src/types/types.ts:3-12`). The generic `openai` provider that OmniRoute uses is not in that list, and `getProviderSettings` has no OmniRoute case (`apps/cli/src/lib/utils/provider.ts:22-55`). I did not check whether other settings paths could inject `openAiBaseUrl` and `openAiIsOmniRoute`.
- Auto-approval is on by default in the CLI; `--require-approval` turns it off (`apps/cli/README.md` "Interactive Mode").

### 7. Reuse assessment for an agentic evaluation harness

#### 7.1 Reuse as is (pure or nearly pure logic, no VS Code coupling by inspection)

- Native tool JSON schemas in `src/core/prompts/tools/native-tools/*.ts`. They are plain OpenAI function definitions. Importing `getNativeTools` brings in the rest of the prompts package, so copy individual files if you want zero coupling.
- `streamIdleTimeout.ts` (`awaitWithStreamTimeout`, `StreamIdleTimeoutError`). Self-contained, 73 lines.
- `tenacity.ts` policy functions. Pure, depends only on a constant from `@roo-code/types`.
- `auditLoop.ts` and `verificationGate.ts`. Dependency-injected and unit-testable without a model (`auditLoop.ts:15-26`). Useful as a verify-then-rework pattern for evaluation episodes.
- `WorkerResult` zod schema (`packages/types/src/model.ts:129-152`). A reasonable structured result contract.
- Loop detector hash and cursor helpers in `ProgressAwareLoopDetector.ts`. The helpers import `ToolUse` and `t` (i18n) from the extension (`:2-3`), so a thin shim is needed.
- The request shape in `openai.ts:119-197`: streaming, `include_usage`, `tool_choice`, `parallel_tool_calls`, partial tool-call assembly. It is a good reference for a client that talks to OmniRoute or a llama.cpp or vLLM server.
- `apps/cli` NDJSON event schema and stdin protocol as a driver interface, if the CLI can be run (see 7.2).

#### 7.2 Needs an adapter

- Running whole tasks: use `apps/cli --print --output-format stream-json --ephemeral` as the driver. It needs the extension bundle built (`pnpm --filter ./src bundle`), Node 20+, and a provider the CLI accepts. For OmniRoute or a local OpenAI-compatible server, the CLI provider list must be extended or settings injected so `apiProvider: openai`, `openAiBaseUrl`, `openAiModelId` and `openAiIsOmniRoute` reach the extension (`provider.ts:22-55`). The upstream README marks the CLI unreleased here, so expect build and drift work.
- `OpenAiHandler` outside the extension: it imports `vscode`-adjacent shared modules and `ApiHandlerCreateMessageMetadata`. Extracting it means carrying `BaseProvider`, `convertToOpenAiMessages`, model info and the `openai` SDK. Alternatively reimplement the 80 lines that matter.
- Timeouts: `getApiRequestTimeout()` reads `vscode.workspace.getConfiguration` (`timeout-config.ts:1,20-22`). Outside VS Code, inject the values. Defaults of 1800 s are far above typical per-turn budgets for a bounded evaluation.
- Per-episode result capture: tool results and token usage are emitted as UI messages (`say`/`ask`), and the CLI turns them into events. Raw failed-request counts, retry counts and retry delays are not in the final result. They show only as `api_req_retry_delayed` messages and console logs (`Task.ts:6232`).
- Isolation: workers get worktrees that copy the current working tree, including uncommitted files (`parallel_tasks.ts` description; `ParallelTaskWorkspace.ts`). A harness would instead start each episode from a clean fixture repo and take the patch with `exportParallelPatch` (`ParallelTaskWorkspace.ts:80`).
- Approvals: for unattended runs, leave auto-approval on, and set the mistake limit and Tenacity explicitly so no `ask` can block the run. The main task asks the user at `mistake_limit_reached` (`Task.ts:3582`) and `api_req_failed` (`Task.ts:6143`). Only worker tasks self-fail instead of asking.

#### 7.3 Avoid

- Importing `Task.ts` or `ClineProvider` directly. `Task.ts` is 6618 lines with webview, telemetry, i18n, checkpoint, MCP, and code-index dependencies. The `AGENTS.md` lifecycle and settings checklists show how much state is shared.
- Using `parallel_tasks` fan-out as an evaluation primitive without controlling it. It routes workers by mode to different saved profiles and OmniRoute tiers and capability lanes, so the model under test may not be the model that does the work. Only `route: null` inherits the mode default (`parallel_tasks.ts`).
- Using OmniRoute tier mapping unless that is what is being evaluated. `applyOmniRouteTierToModel` rewrites the model id (`omniroute.ts:124-132`), and Tenacity "unlimited" only unlocks at `pool/tier1/*` (`tenacity.ts:27-37`).
- Trusting the audit loop as a scoring signal. The verifier is another model run (`auditLoop.ts:153-161`), so its pass is model-judged, not a deterministic test.
- Treating the test suite as a green baseline. The repo's own Phase 0 note records `pnpm test` at 9958 pass and 226 fail, plus 5 type errors at an older commit, d841deb10 (`docs/performance/menagerie-lift-baseline.md`, "Tooling baseline"). I did not run the suite on the current HEAD.
- Depending on the retry clock for timing measurements. Backoff is 5 s doubling to 600 s plus per-second UI messages (`Task.ts:6192-6240`), so it would contaminate latency data if left enabled.
- Credentials: `nix/modes/aar/tools/aar/omniroute.py` and the OmniRoute Skill Hub use a hub key held in VS Code secret storage (`README.md:26-28`). Do not copy those paths.

#### 7.4 Suggested minimal integration shapes

1. Thin: reuse tool schemas, `streamIdleTimeout.ts` and the `openai.ts` request shape in the harness's own loop. The harness owns turns, tools and scoring. Lowest coupling.
2. Medium: drive `apps/cli --print --output-format stream-json --stdin-prompt-stream` per episode against a clean fixture workspace, with `--ephemeral`. This exercises Menagerie's real prompts, tools and retry logic. It is most faithful to how Menagerie behaves, and it needs the CLI and OmniRoute provider adapter from 7.2 first.
3. Do not choose the full extension host (VS Code e2e in `apps/vscode-e2e`). It needs Electron and Playwright and is intended for UI smoke tests (`AGENTS.md` "Test Placement Guidance").

### 8. Open items and limits of this survey

- Not verified by execution: that the CLI builds on this commit, that it runs against a local OpenAI-compatible server, and that `tool_choice` and `parallel_tool_calls` are accepted by the intended server.
- Not inspected in depth: `src/core/condense/`, `src/core/context-management/` (context truncation), `ParallelTaskReader.ts`, the Granite reader paths, `packages/fleet`, and the `fleet/fleet.kdl` topology file.
- Line numbers for `Task.ts` were taken from the clone at the HEAD above. They will drift on any later commit.

# Part 3. Agentic harness (P5-2)
Code: `tools/inkling2-agentic/` (`harness.py`, `selftest.py`, `candidate_tasks.json`). Usage, accounting rules and task provenance are in `tools/inkling2-agentic/README.md`.

- The harness runs a tool-using agent loop against an OpenAI-style endpoint (`--endpoint`, `--model`), in a detached git worktree per task (docker sandbox is the CLI default, untested; `--sandbox none` runs model shell on the host; the candidate bundle loads with `--task ID`).
- It records invalid tool calls, context growth and token counts. If the endpoint omits `usage`, tokens are 0, not estimated. Energy is null without a hook.
- `candidate_tasks.json` holds 14 candidate tasks from real repos. **None have been run.** Pins are release tags resolved to SHAs; validator commands, injected faults, held-out tests and answer keys are not verified, and each task needs a baseline (validators fail before, pass after a reference solution).
- Selftest (stub model on a local HTTP server, throwaway repo): `python3 tools/inkling2-agentic/selftest.py`. Re-run on the merged worktree: 8 PASS lines, `selftest OK`, exit 0. This tests the harness plumbing only. It says nothing about any real model.

# Part 4. Nix module review (P6-3)
The module fixes are in `nix/module.nix`, merged from branch `integration-survey-nix` (commit f30c4e7).
Reviewed: `nix/module.nix` (line numbers are the pre-fix file at 7bc2c89), `docs/nix-flakes-refactored-integration.patch`.
Fix commit in worktree `integration-survey-nix`: f30c4e7.

Checks run: `nix-instantiate --parse nix/module.nix` ok; `statix check` clean; `nix eval --offline .#checks.x86_64-linux.module-eval.buildCommand` gives `echo ok`, so the check's assertions evaluate true (the real `nix build` cannot run: host is aarch64-darwin, check needs x86_64-linux). No `nixfmt`. Nothing was run under systemd or on the host. After the fix, the new attributes (ExecStartPost, Restart, etc.) were parsed and the module evaluated, but their runtime behaviour is untested.

| # | Sev | Location | Defect | Status / reason |
|---|-----|----------|--------|-----------------|
| 1 | high | module.nix:77 | `Restart = "no"`: no restart after a crash. | Fixed: `on-failure`, `RestartSec=10`, start limit 5 per 600 s. Each restart re-takes the lease through the launcher. |
| 2 | high | module.nix:65-83 | No readiness: unit is "active" as soon as the process forks, before the model loads. Basalt exposes `/health` (docs/architecture-decisions.md:47). | Fixed: `ExecStartPost` curl waits on `/health` (IPv6 bracketed), `TimeoutStartSec = readyTimeoutSec` (new option, default 600). The 600 is a placeholder; real load time is unmeasured. |
| 3 | med | module.nix:71-83 | No graceful shutdown settings. | Fixed: `KillSignal=SIGTERM`, `TimeoutStopSec=60`. Not verified that `serve.server` or the engine drains on SIGTERM; needs a test on a non-production run. |
| 4 | med | module.nix:71-83 | No state dir; `ProtectSystem=strict` leaves nothing writable. | Fixed: `StateDirectory=inkling2-rtx`, `PrivateTmp`. Whether Basalt writes anywhere is unknown. |
| 5 | med | module.nix:82 | `ProtectSystem=strict` makes `/run/arcane-gpu` read-only; the launcher or flock may need to create or open the lock file. | Fixed: `ReadWritePaths` = dir of `gpuLockFile`. Depends on `arcane-gpu-lock.service` creating the dir (it is `requires`d). |
| 6 | low | module.nix:71-83 | Logs not identifiable. | Partly fixed: `SyslogIdentifier=inkling2-rtx`. Not fixed: JSON structured logs, because no log-format flag in `serve.server` was verified (source is not in this repo). |
| 7 | low | module.nix:75 | `${lib.escapeShellArgs cfg.extraArgs}` goes into a systemd ExecStart, where `$` and `%` are expanded by systemd. Also the trailing newline from the `''` string. | Not fixed: harmless with default empty args; flag if extraArgs ever carries `$` or `%`. |
| 8 | med | module.nix:15 | Fallback `flock` without `--timeout` waits forever if qwen holds the lease. | Not fixed: now bounded by `TimeoutStartSec` (item 2). `gpu_launch.py` blocking semantics unverified. |
| 9 | med | module.nix (absent) | No `Conflicts=` with the qwen unit. Exclusion relies on the patch assertion and the lock. | Not fixed: the qwen unit name is not known in this repo; adding a guess would be fabrication. |
| 10 | info | module.nix:9,61,78 | Loopback default: host defaults to 127.0.0.1, assertion allows only loopback, `IPAddressDeny=any` plus allow localhost. | Meets requirement. |
| 11 | info | module.nix:27-30, 63 | IQ3_S never auto-selected: `modelPath` has no default, asserted non-empty, nothing fetched, no pack-name logic. | Meets requirement. No IQ3_S guard exists if a user points at an IQ3_S pack; not added (behaviour change). |
| 12 | info | module.nix:67-68 | Not started on boot (`wantedBy = []`, `enable` default false). Rollback = remove the enable line or boot previous NixOS generation; module has no state to migrate. | Meets requirement. |
| 13 | low | patch:36 | `package` hard-codes `x86_64-linux`, duplicating the module default. | Not fixed: patch is a doc artifact; remove the line when applying. |
| 14 | low | patch:43 | `gpuLaunch = ./gpu_launch.py` assumes the file exists next to `inkling2-engine.nix` in the host repo. Not verified. | Not fixed: needs a host repo check. |
| 15 | low | patch:55 | Comment says "(pinned)" but the url has no rev; pinning comes only from flake.lock. | Not fixed: wording only. |
| 16 | low | patch:15 | Imports `inputs.inkling2.nixosModules.default`; needs `inputs` in specialArgs (the qwen wrapper pattern presumably does). Unverified. | Not fixed. |
| 17 | low | patch:30-33 | Assertion for exclusion refers to `config.my.engines.qwen3Native`, which errors if that option is absent. | Not fixed: exists in the host per the patch's own comment, unverified. |
| 18 | info | nix/checks.nix | Check does not cover Restart, ExecStartPost, StateDirectory. | Not fixed: out of scope; real build needs x86_64-linux. |

# Part 5. Ledger update for the orchestrator
Proposed text for `docs/execution-ledger.md`. This file was not edited.

| ID | Item | Status | Evidence | Not done |
|----|------|--------|----------|----------|
| P6-1 | OmniRoute inspection and Inkling provider profile | Static review done; patch drafted | Gap list in `docs/ws-c-integration.md` Part 1; `docs/ws-c-omniroute-inkling.patch` | Patch not applied upstream, not deployed to a running OmniRoute. See the Testing section in Part 1 for what ran. |
| P5-1 | Menagerie reuse survey | Done (read-only) | Part 2, HEAD `6a022be` | Nothing built or run. Behavior claims are from reading code. |
| P5-2 | Agentic harness | Harness written, stub selftest passes | `selftest.py` 8/8 PASS, `selftest OK` on merged worktree | Zero candidate tasks run. No real model run. Docker sandbox untested. Task baselines not established. |
| P6-3 | Nix module review | 18 findings; module fixes merged | Part 4; `nix-instantiate --parse`, `statix check`, offline `nix eval` of module-eval check | No real `nix build` (host is aarch64-darwin, check needs x86_64-linux). Nothing run under systemd or on the GPU host. Restart, readiness, shutdown behavior untested. 600 s ready timeout is a placeholder. No `Conflicts=` with the qwen unit (name unknown). |

Cross-cutting: no measurements were taken in this workstream. Anything described as working was parsed, evaluated or stub-tested only.
