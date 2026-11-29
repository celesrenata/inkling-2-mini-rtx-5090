# WS-A: Qwen comparative baseline preparation

Status: preparation only. No Qwen quality or speed number exists yet, and nothing was started, stopped or written on the host and nothing ran on any GPU for this document; only read-only commands ran on the host. Labels used below:

- **read from code**: a fact read from source or from the host's files (read-only commands: `systemctl cat`, `ls`, `cat`, `sha256sum`, `git show`, `sed`, `grep`, `strings`) on 2026-11-29.
- **UNVERIFIED**: no source or log confirms it.
- **OPEN**: a decision or measurement still outstanding.
- **ESTIMATE**: a simulation or projection, not a measurement.

Raw evidence: `.agents/tasks/inkling-2-mini-rtx-5090-qwen-baseline-prep-2026-11-29/findings-qwen.md` (host and repository reads, 2026-11-29). `qwen27b.service` was `inactive` at the time of reading (agreed window).

## 1. Deployed Qwen (P1-2)

### 1.1 Which revision the unit runs (read from code)

| Item | Value |
|---|---|
| Unit | `qwen27b.service` -> `/nix/store/27dlcninj0izp6ml9f5l7ycl99lc46a0-unit-qwen27b.service`, user `vllm` |
| ExecStart | `gpu_launch.py <python3.12-env>/bin/python3 <RUNTIME>/frontend/server.py --host 127.0.0.1 --port 8010 --max-tokens 262144 --kv-dtype nvfp4 --spec dflash2` |
| Runtime store path (`RUNTIME`) | `/nix/store/879kp9s39sb5j9bagr4p9hh4zz9qvmmv-qwen27b-runtime-files-0.1.0+date=2026-11-26_8489ecb` (contains `frontend`, `engine/python`, `reference`, `bench`; `PYTHONPATH` points at `frontend`, `engine/python`, `reference`) |
| Engine library | `Q27_LIB=/nix/store/bm0yc3msa2h98jzg3h2hs9pnv0x3f3hl-qwen27b-engine-0.1.0/lib/libq27.so` (CUDA 13.3 build, 28,136,312 bytes) |
| Env | `KV_DTYPE=nvfp4 SPEC=dflash2 Q27_DRAFT_QUANT=fp4 WEIGHTS=gdnfp4 MAX_SEQS=4 MAX_TOKENS=262144 MAX_TOKENS_FIT=1 STATE_HOST_CACHE=32 CHECKPOINT_INTERVAL=8192 VISION=host SERVED_MODEL_NAME=qwen3.8-27b-nvfp4 KV_POOL_TOKENS=0 HF_HOME=/var/lib/vllm/models` |
| Model | `/var/lib/vllm/models/hub/models--juzbox--Qwen3.8-27B-NVFP4-GDN/snapshots/3e686408cf61c2b579c67ab21696c9fc94e41e25/`; `chat_template.jinja` sha256 `c3cf9e34abf4f9e36c2d72165aa9c132d3e2a725b6c2586aaa3a8af9d7a81041`; `generation_config.json`: temperature 1.0, top_k 20, top_p 0.95, do_sample true |

**Revision: fork `main` at `8489ecb`** ("updates", 2026-11-26). The host checkout `/home/celes/sources/celesrenata/qwen3-27b-5090` (branch `main`, clean) has HEAD `8489ecb`. All 37 files under `RUNTIME` match `git show 8489ecb:<path>` byte for byte (ok=37, bad=0). The frontend the unit executes is therefore `main@8489ecb`.

- `0594e77c` (`0594e77ca099f397ccefed0c68c981e32869989f`, 2026-10-11, "Link the compared engines and the exact versions measured") is a real commit on the host and Mac checkouts and an **ancestor** of `main`. It is **not** the running revision. Nothing on the host ties it to the running engine: no REVISION file in the store paths, `grep 0594e77` in the host checkout hits only `.git/logs`, and `strings libq27.so` shows no such hash. Where "deployed engine reported as 0594e77c" originated is **UNVERIFIED**.
- The Mac checkout `/Users/celes/sources/celesrenata/qwen3-27b-5090` is at `fcf43ee` (`pr/nixos-flake-celes`). It does **not** contain `8489ecb`, and only 14 of the 37 runtime files match it (`server.py`, `chat.py`, `worker.py`, `tokenizer.py` differ). It is not the deployed code. Do not read it for behavior. The files cited below were copied read-only from the store path to `/tmp/q8489` on the Mac.

### 1.2 Behavior of the deployed frontend (read from code)

All paths are under `RUNTIME`; `server.py` has 1768 lines.

| Topic | Behavior | Source |
|---|---|---|
| Chat template | Rendered by `frontend/tokenizer.py` with jinja2 from the model directory's `chat_template.jinja` (as transformers 5.18 `render_jinja_template`). Tool definitions go into a system block ("# Tools ... `<tools>`"). The generation prompt ends in `<think>\n` (thinking on) or `<think>\n\n</think>\n\n` (`enable_thinking` false). | `frontend/tokenizer.py`, `chat_template.jinja` |
| Tool format and parser | qwen3_coder XML: `<tool_call>\n<function=NAME>\n<parameter=KEY>\nVALUE\n</parameter>\n</function>\n</tool_call>`. `OutputParser` takes reasoning up to `</think>`, content up to the first `<tool_call>`, then `<function=...>` and `<parameter=...>` blocks. Parameter values parse as JSON, else Python literals (True/None), else string. Parsed calls become OpenAI `tool_calls` with `finish_reason="tool_calls"`. Reasoning goes to `message.reasoning_content` and `message.reasoning`, not `content`. A call counts only when the token is the special `<tool_call>` token, so quoting the text is not a call. | `chat.py:21`, `chat.py` ~line 63 |
| Thinking default | `Server(engine, tok, max_tokens, launch)` uses `thinking_default=True`. `template_kwargs` does `kw.setdefault("enable_thinking", thinking_default)`, so thinking is on unless the request says otherwise. | `server.py:740`, `server.py:1752`, `chat.py:363` |
| `reasoning_effort` mapping | `"none"` -> `enable_thinking=False`; `low` -> low; `minimal` -> low; `medium` -> medium; `high`, `xhigh`, `max` -> xhigh; unknown strings are not set. Ignored when the request already carries `chat_template_kwargs.enable_thinking` or `reasoning_effort`. The template accepts only xhigh (default when unset), medium, low; other values raise (HTTP 400 "chat template: ..."). xhigh adds "Reasoning effort is set to xhigh. Please think carefully..."; low adds "Keep your thinking brief..."; **medium adds no instruction text** (same prompt as no effort, apart from the variable). | `chat.py:359-374`, `chat_template.jinja` |
| Sampling defaults | Unset `temperature` -> 1.0, `top_k` -> 20, `top_p` -> 0.95; `min_p`, `presence_penalty`, `frequency_penalty` -> 0. A client that omits temperature gets stochastic sampling at T=1.0. | `server.py:852` (`sampling_of`), `server.py:52` (DEFAULTS) |
| Seed and greedy | `temperature <= 0` is greedy. `self.rng = random.Random(req.get("seed"))`; with speculative decoding `spec_begin(..., seed=rng.getrandbits(63))`. The harness's `temperature 0` is greedy and `seed` matters only for T>0. Bit-reproducibility of greedy output under `SPEC=dflash2`, `MAX_SEQS=4` and the prefix cache is **OPEN** (item d below). | `engine/python/q27lib.py:231,233`, `worker.py:79`, `worker.py:662-680` |
| `max_tokens` | `max_new = body.get("max_completion_tokens") or body.get("max_tokens") or left`; `left = max_tokens_server - prompt_tokens - SPEC_MARGIN(16)`. A prompt with `left <= 0` returns HTTP 400 "This model's maximum context length is N tokens. However, your request has M input tokens." The harness `ChatClient` marks 400/413/422/503 as `capacity_refused` when the text contains a word from `REFUSAL_WORDS` in `iq/server.py`; "context" is one, so this message qualifies. `max_tokens` counts reasoning plus answer tokens. `MAX_TOKENS_FIT=1` can lower the effective limit to what VRAM fits, so read `GET /v1/models` `max_model_len` before a run. | `server.py:1155`, `server.py:840`, `iq/server.py` |
| `usage` and `timings` | Non-stream response has `usage {prompt_tokens, completion_tokens, total_tokens, prompt_tokens_details.cached_tokens}` and llama.cpp-style `timings {cache_n, prompt_n, prompt_ms, prompt_per_token_ms, prompt_per_second, predicted_n, predicted_ms, predicted_per_token_ms, predicted_per_second, draft_n, draft_n_accepted}`. `prompt_per_second` uses really prefilled tokens. TTFT is not a response field. Streaming puts `timings` on the last chunk (or with `stream_options.include_usage`). `completion_tokens` includes thinking tokens. | `server.py:705-735` |
| `/metrics` | Plain `key value` lines: `q27:num_requests_running`, `q27:num_requests_waiting`, `q27:target_seqs`, `q27:engine_seqs`, `q27:kv_free_pages`, `q27:kv_checkpoint_only_pages`, `q27:prefix_cache_checkpoints`, `q27:prefix_cache_evictions_total`, `q27:prompt_tokens_total`, `q27:cached_tokens_total`, `q27:prefill_tokens_total`, `q27:generation_tokens_total`, `q27:engine_busy_seconds_total`, `q27:requests_total`, `q27:requests_finished_total{reason=...}`, `q27:spec_verify_calls_total`, `q27:batched_steps_total`, `q27:preemptions_total`, `q27:admission_blocked{reason="kv"\|"speed"}`. No per-token latency histogram, no VRAM or power metric. VRAM and power come from `nvidia-smi` (the server's NVML sampler feeds `/ui` only). | `server.py:1032`, `worker.py:905` |
| `/tokenize` and others | `POST /tokenize` takes `{prompt}` (raw text, `encode(prompt)`) or `{messages}` (rendered with `tools`) and returns `{tokens, count, max_model_len}`. Also `/v1/chat/completions`, `/v1/messages`, `/v1/responses`, `/detokenize`, `/health` (503 until ready; "on demand" when idle-unloaded), `/v1/models`, `/version` ("q27-phase6"). Idle unload exists (`--idle-unload`); `ENGINE_AUTOSTART` defaults to 1, so the first request after idle loads the engine. | `server.py:1574-1579` |

## 2. What real clients send (P1-3)

Sources: Menagerie `celesrenata/menagerie` @ `6a022be948186c0f76c11971b1942f67f9414582` (a Roo/Zoo Code fork, VS Code extension) and OmniRoute `celesrenata/OmniRoute` @ `1f4b0638bfe9c9f86d6df51a5c5c2aaf12a638b7` (branch `release/v3.8.52`, shallow clone). **No request logs were read.** Everything below is from code and tests (read from code).

### 2.1 Menagerie

Files: `src/api/providers/openai.ts`, `src/api/providers/base-openai-compatible-provider.ts`, `src/core/task/Task.ts`, `src/api/transform/reasoning.ts`, `src/api/providers/omniroute.ts`.

- `stream: true` with `stream_options: {include_usage: true}`.
- `temperature` is sent only when the user set `modelTemperature` (`openai.ts:171-181`: "otherwise omit it so the server's own default applies instead of forcing 0"). `defaultTemperature: 0` (`openai.ts` ~350) is an internal value, not the request. Against the Qwen server an omitted temperature means T=1.0, top_k 20, top_p 0.95.
- `tools` use native tool calling (`convertToolsForOpenAI(metadata.tools)`), `tool_choice: "auto"` (`Task.ts:2301, 5332, 5776`) or a forced choice for parallel-task mode (`Task.ts:5980`), and `parallel_tool_calls: true` (`Task.ts:2302` and others; false only with forced parallel tasks).
- `max_completion_tokens` (not `max_tokens`) is sent only if `metadata.maxOutputTokens` is set or `includeMaxTokens === true` (`openai.ts:603-625`). Qwen reads `max_completion_tokens` first.
- `reasoning_effort`: `getOpenAiReasoning` (`src/api/transform/reasoning.ts:127`) sends it only when the custom model info has `reasoningEffort` and `supportsReasoningEffort` and the setting is not `disable`/`none`; otherwise it is omitted. Prior assistant `reasoning_content` is sent back verbatim (`openai.ts:321` comment).
- Menagerie reaches Qwen through OmniRoute (`src/api/providers/omniroute.ts`, OpenAI-compatible with an OmniRoute base URL), model id `vllm/qwen3.8-27b-nvfp4` per OmniRoute's test fixture.

### 2.2 OmniRoute (`open-sse/`)

- A `vllm` provider exists in the self-hosted group (`executors/default.ts:388`). The 5090 is addressed as `vllm/qwen3.8-27b-nvfp4`. The real tokenizer `/tokenize` on esnixi 127.0.0.1:8010 serves as ground truth (`tests/unit/fixtures/zooLikeBody.ts`: a real Zoo Code body of 113 messages and 22 tools was 53,976 tokens; with reasoning renamed to `reasoning` it would render as 154,252, so the translator strips it; `tests/unit/context-estimate-calibration.test.ts` header).
- Effort handling is in `executors/base/reasoningEffort.ts`. xhigh is "OmniRoute-internal" and is downgraded to `high` for models that reject it. For `ollama-local` qwen3.5/3.8 the registry declares `["low","medium"]` and omits the field above the ceiling because the Ollama template raises on `high`/`xhigh`. For the `vllm` provider no per-model declaration was found, so a client `high` would reach Qwen as `high`, which the Qwen server maps to xhigh without error. **Which value the production route actually sends is UNVERIFIED** and needs a request log.
- `services/qwenThinking.ts`: when `thinking: true`, `enable_thinking: true` or `thinking.type == "enabled"` is in the body, `tool_choice` `required` or an object is rewritten to `auto`.
- Pre-flight input estimate (`handlers/chatCore/contextEstimateConfig.ts`) is chars/4 x 1.10, calibrated against the Qwen `/tokenize` (-5.2%).

### 2.3 Sizing note

The harness sizes a prompt with `TokenCounter.remote(...)`, which POSTs `{"prompt": text}` to `/tokenize` (`server.py:1578`, `encode(prompt)`, raw text, no chat template) on the joined message contents. The served prompt is larger (template tokens, plus the tools block for toolcall), so `usage.prompt_tokens` differs from the target. The 256K class needs the `SPEC_MARGIN` of 16 plus output headroom. `/tokenize` with `messages` and `tools` returns the exact rendered count.

### 2.4 Conclusion

Default real traffic to Qwen, read from code (production effort **UNVERIFIED**): thinking on (server default), `reasoning_effort` usually omitted (template xhigh), temperature omitted (T=1.0, top_k 20, top_p 0.95), tools with `tool_choice: auto` and `parallel_tool_calls: true`, `max_completion_tokens` often omitted (server's remaining context), streaming.

The harness differs in four ways: temperature 0 plus seed, `reasoning_effort: low`, `max_tokens` fixed per test, no streaming and no `parallel_tool_calls`. The protocol below states which arm is primary.

## 3. Equal-semantics protocol

1. **Same semantic tasks.** Items are paired by `(test, item_id)` plus a `semantic_key`. `needle` truth carries measured `depth`/`distractor_depth` floats and `toolcall` truth carries the `source` text; both vary with the tokenizer, so the key drops those layout fields. A planner check with two `TokenCounter.approximate` counters (3.4 vs 4.2 chars/token, seed 1234, ctx 32768) gave the same `case_id` and different truth for needle and toolcall, and identical truth for crossfile, contradiction, codeedit and retention. Builders and `fixtures_full_hashes.json` stay unchanged.
2. **Each model's own rendering.** Each model's own tokenizer sizes the filler to the same target context. Each model uses its own chat template and tool schema rendering (Qwen: qwen3_coder XML in a system block, section 1.2).
3. **Token caps per task.** Caps are per task, not per token count: the `MAX_TOKENS_OVERRIDE` ceilings of 6,144, 8,192 and 12,288 apply to both models. They are ceilings that should not bind. Truncation is reported per model by gate T instead of equalising token counts.
4. **Primary arm.** Greedy: `temperature 0`, `seed`, `reasoning_effort low`. This matches existing Inkling runs and the 3-repeat noise floor.
5. **Secondary arm.** Client-default: omit `reasoning_effort`, omit `temperature`, 3 seeds. It approximates what Menagerie/OmniRoute send (section 2.4).
6. **Capacity.** A context above 262144, or above `/v1/models` `max_model_len` minus 16 (`SPEC_MARGIN`) minus the task cap, is `capacity_refused`, not a failure.
7. **Sizing.** `/tokenize` on the raw prompt gives the filler size. The difference between `/tokenize` with `messages` and `tools` and the raw prompt count gives the template and tools overhead.
8. **No cross-model KLD or top-1.** Only task-level scores, truncation and speed are compared.

### 3.1 OPEN items

- **(a) OPEN:** which `reasoning_effort` the production route sends. Needs an OmniRoute request log.
- **(b) OPEN:** whether the Inkling effort for the secondary arm is `low` or its default. `docs/model-contract.md` says thinking cannot be disabled.
- **(c) OPEN:** quality on the live service versus a window (the ledger's open question).
- **(d) OPEN:** greedy reproducibility under `SPEC=dflash2` plus `MAX_SEQS=4`. The 3 repeats measure it.
- **(e) OPEN:** margins for a model-vs-model comparison. They are inherited from the KV gates; the user confirms.
- **(f) OPEN:** a third repository set. It needs the user (vendoring and license).

## 4. Fixture splits and power (P2-3, P2-4)
Source: `tools/inkling2-quality/iq/splits.py` (read from code). `run --split NAME [--holdout-ledger PATH] [--label TEXT]` refuses a seed outside the split (rc 2), passes the split's task ids to the code-edit builder, and records `split` and `label` in the run info only when set. Default builder output is unchanged (`fixtures_full_hashes.json` is identical).
| Split | Seeds | Code-edit tasks (of 38) | basalt / qwen tasks | Use |
|---|---|---|---|---|
| development | 100-199 (100) | 11 (`sha256(id)[:8] % 4 == 0`) | 10 / 1 | tuning, any number of runs |
| regression | 1234 only | all 38 | 31 / 7 | the seed of every archived result |
| qualification | 2000-2009 (10) | 18 (`% 4` in 1, 2) | 14 / 4 | the model comparison, repeats allowed |
| holdout | 9000-9004 (5) | 9 (`% 4 == 3`) | 7 / 2 | run once per label |
Holdout runs once: `run --split holdout` needs `--label`, and registers `{label, signature, utc}` in `results/holdout-ledger.json` before the first request. A second registration of the same label is refused (rc 2). A resumed run (same results dir and signature) is the same registered run and is not re-registered.
**Not repository-disjoint.** The vendored corpus and the code-edit pool contain two repositories (basalt, qwen). The splits are seed-disjoint, and the code-edit tasks are function-disjoint, but every split draws filler and tasks from the same two repositories. A third repository set is OPEN (3.1 (f)); it needs the user (vendoring and license).
### 4.1 Power (ESTIMATE)
`inkling2-quality split-power` writes `results/2026-11-29-ws-a-power/split-power.md`. It is an ESTIMATE: a normal approximation from the archived fp8 vs compressed-KV results (`legacy`, `f6`, `k8v4`), not Qwen data. SE = sqrt(V0 / K), where V0 is the per-cluster variance at true effect 0. Gates with no archived discordant item use the `power.py` design floor d = 0.04 (marked in the table). Gate S uses the toolcall score discordance as a proxy, because no semantic metric is archived.
Clusters for 80% power to pass at true effect 0 (ESTIMATE), against one `full3` run:
| Gate | K80 | clusters in one run |
|---|---|---|
| G1 pooled | 785 | 391 |
| G2 needle | 102 | 19 |
| G2 crossfile | 50 | 120 |
| G2 contradiction | 3 | 72 |
| G2 toolcall (floor) | 25 | 150 |
| G2 codeedit (floor) | 25 | 30 |
| T truncation | 424 | 391 |
| S toolcall proxy (floor) | 25 | 150 |
Reading (ESTIMATE): one `full3` run is too small for G1 (about 2 runs needed), T (about 1.1 runs) and the needle G2 (about 5.4 runs). Pooling the 10 qualification seeds gives enough clusters for all of them; the 5 holdout seeds do not for needle G2 (pass probability 0.78 at effect 0). Code-edit tasks repeat across seeds, so pooled seed counts overstate independent code-edit clusters (not modelled).
## 5. Reproducible Qwen run (P1-5, P1-6; nothing executed)
`tools/inkling2-quality/run-qwen-baseline.sh` is written and syntax-checked (`bash -n`, a selftest). It has **not been run**. No Qwen quality, speed, VRAM or power number exists. Running it needs the window or live-service decision (3.1 (c)) and the user's confirmation of the arms and margins (3.1 (b), (e)).
### 5.1 What the script does (read from code)
Environment: `ENDPOINT` (default `http://127.0.0.1:8010`), `SERVED` (`qwen3.8-27b-nvfp4`), `OUT`, `SEED` (2000), `PRIMARY_REPEATS` (3), `SECONDARY_REPEATS` (1), `KV_LABEL`. Steps, in order:
1. Preflight, read-only: `/health`, `/v1/models` (records `max_model_len`), a `/metrics` snapshot. It exits with code 3 if `q27:num_requests_running` or `q27:num_requests_waiting` is non-zero, because a busy service contaminates the speed numbers.
2. `run --dry-run` with `--endpoint`, which contacts nothing and uses the approximate token counter. Its prompt hashes are not the real-tokenizer hashes; those come from the first real run's `results.json`, which is also the first place `/tokenize` is hit.
3. A background `nvidia-smi` sampler (`timestamp,power.draw,memory.used,utilization.gpu,clocks.sm`, 1 s) to `$OUT/gpu.csv`, stopped by a `trap`.
4. Primary arm: `PRIMARY_REPEATS` runs of `run --profile full3 --split qualification --seed 2000 --label qwen-primary-rN` with the harness defaults (greedy, effort `low`). The repeats use the same seed on purpose: they measure greedy reproducibility (3.1 (d)) and give the noise floor.
5. Secondary arm: `SECONDARY_REPEATS` run(s) with `--effort default --temperature default`, seeds 2000, 2001, ... The protocol in section 3 asks for 3 seeds; the script default is 1, so set `SECONDARY_REPEATS=3` once the user confirms (OPEN).
6. Around each run, `/metrics` before and after, and a diff of `q27:prompt_tokens_total`, `q27:generation_tokens_total`, `q27:engine_busy_seconds_total` (counters) and `q27:kv_free_pages` (a gauge, so before and after are shown).
7. `speed-summary RUN_DIR --gpu-csv gpu.csv` per run.
### 5.2 Outputs and what they mean
| Output | Meaning |
|---|---|
| `$OUT/primary-rN/results.json`, `summary.md` | Quality items. Each item stores `semantic_key`, `prompt_tokens`, `seconds` and the server's `timings` (when the response has them). |
| `$OUT/primary-rN/speed-summary.md` | Per (test, context): median `prompt_per_second` and `predicted_per_second` from `timings`, median request seconds, median prompt tokens, then the GPU window. `timings` key names were read from the Qwen server code (`findings-qwen.md` section 2). |
| `$OUT/gpu.csv` and the GPU block | Mean and max power (W), trapezoid energy (J), peak memory (MiB), mean utilization. The window is run start to run start plus `seconds`. Power and memory are for the whole card, so any other process on the GPU is included. |
| `$OUT/metrics-diff-TAG.txt` | Engine-side token and busy-second counters for the run, a cross-check on the per-request numbers. |
Not captured: TTFT and inter-token latency. The harness sends non-streaming requests, and TTFT is not a response field (`findings-qwen.md` section 2). Per-request `seconds` is end-to-end wall time including thinking. Quality numbers from the live service share the card with real traffic only if the preflight is overridden; the script does not override it.
### 5.3 Comparing with Inkling
`inkling2-quality compare-models INKLING_RUN QWEN_RUN [--floor INKLING_RERUN] [--out DIR]` pairs items by `(test, item_id)`, requires equal `seed` and profile, requires equal `semantic_key` for every pair (`--allow-missing-key` pairs runs that predate the key), does not require equal `max_context` or `prompt_hash`, skips gate G4, and refuses runs that contain KLD entries. Labels come from `--label`. The output starts with "model comparison: decision aid, margins inherited from the KV gates (OPEN: user confirms)" and lists the median `prompt_tokens` ratio per context. The Inkling run must use the same split, seed and profile (`run --profile full3 --split qualification --seed 2000 --label inkling ...`). The verdict stays INCONCLUSIVE without `--floor`, because the validity check needs a noise floor. No Qwen-vs-Inkling comparison has been run.
Run options added for this (read from code): `run --effort default` omits `reasoning_effort`; `run --temperature default` omits `temperature`; `--temperature X` sends the float X. All three are recorded in the run info and in the run signature only when non-default, so earlier signatures and `fixtures_full_hashes.json` are unchanged.
## Ledger update (for the orchestrator to merge)
Same table shape as `docs/execution-ledger.md` section 2. `docs/execution-ledger.md` is not edited by this workstream. Commit shas are on branch `qwen-baseline-prep` (base `7bc2c89`); they change if the branch is rebased, so re-read `git log` after the merge step.
| WP | Task | Status | Depends | Gate / next |
|---|---|---|---|---|
| P1-1 | Harness attaches to an external OpenAI-style server (`run --endpoint`) | Unchanged. Existing row stays as written (DONE at `94f1d6a`). This workstream added run options on top of it (section 5.3), not a change to the row. | none | |
| P1-2 | Read the deployed Qwen revision and its template/tool parser; confirm which checkout the service executes | **DONE** (read-only, 2026-11-29; commit `9e4b628`). Running frontend is fork `main@8489ecb` (37/37 runtime files byte-equal); `0594e77c` is only an ancestor, its link to the engine UNVERIFIED; Mac checkout `fcf43ee` is not the deployed code. See `docs/ws-a-qwen-baseline.md` section 1 and `findings-qwen.md` sections 1-2. | none | Thinking default on, effort map low/medium/xhigh, T<=0 greedy: fixes the methodology in section 3. |
| P1-3 | Equal-semantics protocol: same tasks, each model's own template and tool schema; thinking/effort matched to what OmniRoute/Menagerie send; caps per task | **DONE with OPEN** items (a)-(f) (commit `9e4b628`). Protocol in `docs/ws-a-qwen-baseline.md` sections 2-3 from code reads (Menagerie `6a022be`, OmniRoute `1f4b0638`); no request logs read, production effort UNVERIFIED. Open: (a) production effort needs an OmniRoute request log; (b) Inkling effort for the secondary arm; (c) live service vs window; (d) greedy reproducibility under `SPEC=dflash2` + `MAX_SEQS=4`; (e) margins for a model-vs-model comparison; (f) third repository set. | P1-2 | Primary arm greedy + effort low; secondary arm client-default. User confirms (b), (e), (f). |
| P1-4 | Qwen's 262144 limit and tokenizer sizing | **Sizing note** (section 2.3, 3 item 6-7): `/tokenize` on the raw prompt sizes the filler, the served prompt is larger by template and tools overhead (`/tokenize` with `messages`+`tools` gives the exact count); contexts above 262144 or above `max_model_len` minus 16 minus the task cap are `capacity_refused`. The script reads `max_model_len` into `$OUT/models.json` in preflight. Not yet exercised against the real endpoint. | P1-1 | The row stays READY until a real preflight has run. |
| P1-5 | Qwen quality run `full3` on deployed config, 3 repeats for noise floor | **READY to run via `tools/inkling2-quality/run-qwen-baseline.sh`; BLOCKED on the window / live-service decision** (not executed; commit of this FEAT). 3 primary repeats (greedy, same seed 2000, `--split qualification`) and 1 secondary repeat by default (`SECONDARY_REPEATS` env). | P1-1..4, window | The script aborts if the service is busy. |
| P1-6 | Speed/latency/VRAM/energy for Qwen as deployed | **READY to run via the same script; BLOCKED on the window.** Captures per-request `timings`, `/metrics` before/after, `nvidia-smi` samples (power, memory), `speed-summary`. TTFT and ITL are not captured (non-streaming). | window | |
| P2-2 | Gates T (enforced), S, U, A with three-valued verdicts, pre-registered in `docs/quality.md` before data | **DONE** (CPU only; commit `855348f`). Margins T 2 pp, S/U/A 5 pp are proposals the user confirms; G1-G4 unchanged. | none | |
| P2-3 | Fixture splits: development, regression, qualification, holdout; `run --split/--label`, holdout-once ledger | **DONE** (CPU only; commit `8fcbc93`). Splits are not repository-disjoint (two repositories); third repository set OPEN. See section 4. | P2-2 | Holdout runs once per label. |
| P2-4 | Cluster-variance power script on existing results | **DONE** (CPU only; commit `8fcbc93`). `inkling2-quality split-power`; `results/2026-11-29-ws-a-power/split-power.md`, ESTIMATE (archived KV-format results, not Qwen data). | P2-3 | One `full3` run does not reach 80% power for G1, T or needle G2 at effect 0; pool qualification seeds. |
| P2-5 (new) | Cross-model compare, endpoint run options, speed/power capture, Qwen run script | **DONE** (CPU only; this FEAT's commit, see `git log` on the branch). `compare-models`, `run --effort/--temperature default`, `speed-summary`, `run-qwen-baseline.sh` (not executed). | P2-2, P2-3 | Feeds P1-5 and P1-6, then the P1-7 decision matrix. |
Change log row to add to `docs/execution-ledger.md` section 3 (Date, Commit, Entry; replace `<this FEAT>` with the sha after the merge step):
`| 2026-11-29 | 9e4b628, 855348f, 8fcbc93, <this FEAT> | WS-A Qwen baseline preparation: deployed-revision findings and protocol; gates T/S/U/A; fixture splits and split-power ESTIMATE; `compare-models`, `run --effort/--temperature default`, `speed-summary`, and `run-qwen-baseline.sh` (written, not executed). No Qwen number exists; nothing was started, stopped or written on the host and nothing ran on a GPU; only read-only commands ran on the host. |`
