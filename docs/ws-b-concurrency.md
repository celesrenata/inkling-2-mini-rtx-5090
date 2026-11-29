# Workstream B (concurrency): Basalt batching survey, KV-format multi-session audit, load tool, GPU run plans
**Nothing here ran on a GPU.** This is a source read (CPU only), a load-generator tool whose selftest ran on the Mac against a stub server, and run plans. Tags: **read** = taken from a file at the cited line; **inferred** = follows from the cited control flow but nobody ran it; **estimate** = arithmetic, not a measurement; **hypothesis** = a prediction the GPU window must confirm. No latency, throughput, power or capacity number in this document is a measurement of Inkling.

Citations: `basalt:PATH:LINE` is the Basalt clone at the pin `6035661e` (`/tmp/basalt`, read-only, `git status` clean). `patch:00NN:LINE` is a line of `patches/00NN-*.patch` in this repository. `repo:PATH` is this repository.

## 1. Corrections to the ledger's P3-1 entry
| P3-1 said | Source says |
|---|---|
| Inkling adapter caps a window at "128 rows" | `kBatchRows = 320` rows across conversations, "64 slots x 5" (`basalt:include/basalt/models/inkling2/kernels.hpp:29`); one conversation's window is `kDecodeRows = 16` (`:28`), and a batch round gives one slot at most `1 + kSpecMax = 5` rows (`basalt:src/program/serve/batch_plan.hpp:46,52-60`). 128 appears in `docs/design/batching.md:167` only. |
| `model parking (serve/parking.py)` | `serve/parking.py` is the **model** cache: whole engine processes asleep in RAM (`basalt:serve/parking.py:1-5`). Conversation parking, the one that matters for agents, is `pool_park` in `basalt:src/program/serve/session_engine.cpp:543-596`. |
| `--slot-full-context` listed as present | Not an Inkling flag at the pin. It exists only in the qwen4exp loader (`basalt:src/models/qwen4exp/load/cache_size.cpp:156,209`), and the server test says it "is gone as a server option" and the engine refuses it (`basalt:serve/tests/test_config.py:507-514`). |
| Prometheus "TTFT, TPOT" | They are histograms: `basalt_time_to_first_token_seconds`, `basalt_time_per_output_token_seconds`, `basalt_request_duration_seconds` (`basalt:serve/prometheus.py:207-210`). Bucket edges `:12-14`. |
| `BYIELD` / read-beside-decode implied for Inkling | Implemented only in the qwen4exp runtime (`basalt:src/models/qwen4exp/serve/prompt_read.cpp:35-139`). The shared engine that serves Inkling treats `BYIELD` as a no-op (`basalt:src/program/serve/commands.cpp:101`). See gap G1. |

## 2. Capability table (Basalt `6035661e`, Inkling 2 Mini through the shared session engine)
Inkling has no serving runtime of its own: it is served by `SessionRuntime` (`basalt:src/program/serve/session_engine.cpp`) and the shared rounds (`basalt:src/program/serve/batch_round.cpp`), per `basalt:docs/design/batching.md:20-22,155-173`.

| Capability | Status | Evidence (read) | What is missing or unproven |
|---|---|---|---|
| Independent sequences | **Yes**, up to 64 | One `ModelSession` per slot, owns caches, rings, drafter context, sampler, logits (`batching.md:24-25,84-91`). `max_slots() = kWindowSegsMax = 64` (`basalt:src/models/inkling2/adapter.cpp:50`, `basalt:include/basalt/kernels/window_segs.hpp:16`); start refuses more (`basalt:src/program/cli/arguments.cpp:158-159`). Server `--parallel` 1..64 (`basalt:serve/config.py:19,552`). | Bitwise identity of slot vs alone is a design contract (`batching.md:270-280`), checked by `--diag-batch-check` and `tools/batch_identity.py`. Never run by us with our KV formats (section 3, plan B1). |
| Continuous batching | **Yes** | `batch_round()` builds a window for every active ready slot each round (`basalt:src/program/serve/batch_round.cpp:268-281,285-340`); the dispatch loop runs a round only when no input line waits, so a new admission lands between rounds (`basalt:src/program/serve/commands.cpp:62-71`). Windows packed first-fit into passes of at most `batch_rows()` rows (`batch_round.cpp:343`, `batch_plan.hpp:108`). Rows per slot are capped by active count: 2 at 24 or more active, 3 at 6 or more, 5 at 2 or more (`batch_round.cpp:304`). | Throughput under 16 to 32 slots with a 5090's expert placement is unmeasured. At 24+ active slots speculation is cut to 2 rows per slot, so acceptance-driven speedup at 32 agents is expected to shrink (**hypothesis**). |
| Mixed prefill + decode | **Partial** | Only a text part of at most `kWindowReadMax = 128` tokens before the last prompt token rides in decode windows (`basalt:src/program/serve/request.hpp:128`, `session_engine.cpp:1102-1111`, `batch_round.cpp:41-50`, Inkling `prompt_fold_window = kWindowRows` at `basalt:src/models/inkling2/session.cpp:834`). Everything longer calls `prefill_chunk` synchronously inside the request handler (`session_engine.cpp:1126-1146`). The engine loop handles one input line to completion before `dispatch()` runs another round (`commands.cpp:62-71`). | **Inferred:** while one request reads a 64Ki prompt, every other slot's decode is stalled for the whole prefill. Basalt has chunk-interleaving only in qwen4exp (G1). Stall length is unmeasured; the load tool's ITL tail and the `PP`/`PL` progress lines are the instruments. |
| Per-session speculative state | **Yes** | DSpark drafter context per session (`batching.md:160-161,170-173`; `basalt:src/models/inkling2/dspark.cpp:323-332` `dspark_session_bytes`); per-slot drafts and chances (`basalt:src/program/serve/state.hpp:321-323`); rows by joint chance (`batch_plan.hpp:52-80`); batched draft pass `draft_batch` (`basalt:src/models/inkling2/session.cpp:840-848`); per-slot accepted/offered in `BDONE` (`batch_round.cpp:254-256`) and per-position tallies (`basalt:src/program/serve/console_stats.hpp:106-110`). | Draft rows per slot shrink as slots grow (above). Greedy equivalence under rollback with several sessions is covered by the batch identity tool, not run for kivi (B1). |
| Prefix cache | **Partial** | Per slot the finished conversation stays for the next turn (`state.hpp:301-302`); the server prefers the free slot holding the longest prefix, and the session's own slots first (`basalt:serve/engine/process.py:1746-1772`, session from headers `basalt:serve/handler.py:134-143`). Checkpoints at the last turn boundary, at a root (system prompt) boundary and every `--prompt-cache-every` (default 16384) tokens; `--prompt-cache N` default 6 (`basalt:src/program/serve/request_prefill.cpp:27-58`, `basalt:src/program/cli/help.cpp:89,110`). A RAM/disk conversation cache is matched by token prefix (`basalt:src/program/serve/request_restore.cpp:171`). | **No live copy between slots for Inkling:** `slots_share_cells() == false` (`session_engine.cpp:457`), so the slot-to-slot branches in `request_restore.cpp:152-170,282-317` do not run. Whether agent 2 reuses the system prompt agent 1 read, with default flags (conversation cache budget 0, `help.cpp:93`; 6 checkpoints for up to 32 agents), is **not established by reading**. Plan B2 and the load tool's `--shared-prefix-chars` measure it through `cached_tokens` and `basalt_prefix_cache_hit_tokens_total`. |
| Cancel | **Yes**, with one shared flag | Client disconnect sets the request's cancel event (`basalt:serve/handler.py:301-317,883`); a request still queued ends as `cancel` (`basalt:serve/service.py:1536-1563`); a running batch slot gets `BSTOP <slot>` (`basalt:serve/engine/process.py:1053-1060`) and ends at its next window with finish `cancel`, keeping its conversation (`commands.cpp:94-98`, `batch_round.cpp:271-276,203`). A prompt read polls `halted()` per chunk (`session_engine.cpp:1143-1158`, `basalt:src/program/serve/protocol.cpp:132-137`). | `STOP` is one engine-wide flag (`protocol.cpp:281`, cleared at the next request start, `basalt:src/program/serve/request_parse.cpp:12`), not addressed to a slot. **Hypothesis to test (B3):** a STOP for request A that lands while request B is already reading its prompt aborts B. Latency of a cancel during prefill is one prompt chunk (4096 rows per `kPromptChunk`, `docs/kv-kivi.md` item 8); during speculative decode, one window. Both unmeasured. |
| Park / restore | **Yes** | Under pool pressure, or after `kParkAfterBusy = 15` s idle beside work (`state.hpp:356-363`), the longest-idle conversation leaves VRAM: to RAM outside the conversation budget when RAM admits it, else kept on disk if the disk tier has it, else **dropped** (`session_engine.cpp:543-596`, `pool_back` `:599-613`). Restore is by token-prefix match (`request_restore.cpp:171`). | A dropped conversation costs its agent a full re-prefill. How often that happens when 8 agents hold 64Ki each is the capacity question (B4). kivi5 checkpoints and parking (patch 0021) have never run on a GPU (`docs/kv-kivi.md`). Park and restore time at 64Ki is unmeasured. |
| Fairness | **FIFO and round-robin only** | Admission is first come with at most `OVERTAKE_MAX = 4` overtakes for a prefix hit (`basalt:serve/engine/slots.py:6,42-50`); KV room is granted to the oldest request first (`slots.py:52-75`, `session_engine.cpp:990-1000`); every ready slot gets one window per round (`batch_round.cpp:277-278`). Under room shortage the **newest** running slot ends with finish `room` (`session_engine.cpp:1020-1026`). | Row shares follow draft confidence, not entitlement (`batch_plan.hpp:52-80`), so a slot with poor acceptance gets fewer rows. No per-session rate, weight or deadline. No fairness metric in `/metrics`. The load tool reports Jain indices. |
| Admission control | **Partial** | Hard slot count (`--parallel`). KV-gated admission: a batch request the pool cannot back answers `BWAIT`, no admission runs while a running slot waits for room, and the server asks again after the next `BDONE` (`session_engine.cpp:1034-1051`, `basalt:serve/engine/process.py:1013-1015`). Start check: `--max-context C with N slots needs a KV pool of X MiB` (`basalt:src/models/inkling2/model.cpp:455-468`). With nothing running, an oversize prompt gets `ERR the KV pool has no room for this prompt` (`session_engine.cpp:1051`). | No queue-depth limit, no per-request timeout, no projected-need admission (a request is admitted on the room for its prompt plus one window, `session_engine.cpp:1036`, then may be ended `room` mid-generation). None found in the files read. |
| Dynamic KV | **Yes** | One pool per card; each cache reserves the whole context's address range and maps granules as the conversation grows (`batching.md:93-113`, `model.cpp:455-470`; `ensure_positions` `session.cpp:918-950`; `trim_to` `session.cpp:1036-1054`; `kv_back`/`kv_trim`/`kv_pool_line` `session.cpp:1286-1300`). `--no-kv-pool` gives each slot its own fixed whole-context KV (`config.py:557-560`). | Allocation is first come. Pool free MiB is not exported to `/metrics`; only the startup `KV pool` line and the per-park log lines carry it. |
| Per-request context guarantee | **No** | Every slot may reach the whole `--max-context` (`batching.md:95`, `basalt:serve/config.py:552-556`), but the pool is shared. The startup line `KV pool: M MiB, E*N positions across the N slots (E a slot when all are full; one slot can reach R)` prints the figure that **is** guaranteed, `E` per slot, and the most one slot can reach, `R` (`model.cpp:575-594`). | A request past `E` positions can be ended with finish `room` while others hold the pool (`session_engine.cpp:1020-1026`). Nothing reserves a slot's share. Capacity must be read per `--slots` value from that line: it depends on the slot count through per-slot buffers and a graph reservation (section 6, B4). |

### Arithmetic from the measured single-slot pools (estimate)
Measured single-slot pools at `--max-context 1048576` (`docs/kv-kivi.md` "First GPU result", `results/2026-11-29-kivi5/`): fp8 524,288, k8v4 616,038, nvfp4 747,110, kivi5 704,512 (the 0016..0021 build), kivi5i4 728,056, k5v4 688,120 positions. The mission matrix totals are 262,144 (1x256Ki, 2x128Ki, 4x64Ki, 8x32Ki), 524,288 (8x64Ki, 16x32Ki, 32x16Ki) and 1,048,576 (8x128Ki). **Estimate, if every agent really fills its context:** 8x128Ki needs 1,048,576 positions and exceeds every pool above, so it cannot run with all agents full whatever the scheduler does; the 524,288 cells fit only formats with a pool above 524,288 plus the per-slot overhead, which is the part this document does not know (fp8 at exactly 524,288 has no margin). These pool numbers are single-slot; more slots shrink the pool (B4), so they are an upper bound, not a prediction.

### Real gaps (ranked by what an 8 to 32 agent coding load will meet)
- **G1. Prefill stalls every decoding slot** for Inkling: no chunked-prefill interleave in the shared engine (`commands.cpp:62-71,101`; `session_engine.cpp:1126-1146`). Inferred, unmeasured; the likely first-order p99 ITL problem when agents submit 32Ki to 256Ki prompts while others decode.
- **G2. No per-request context guarantee or reservation**, and `room` terminates the newest running request mid-answer (`session_engine.cpp:1020-1026`). For "useful long context per agent" a guarantee or a projected-need admission rule is missing.
- **G3. Cross-agent prefix reuse is not live** (`slots_share_cells` false). With defaults it relies on the 6-checkpoint cache and a conversation cache that is off. 16 to 32 agents sharing a repo-scale system prompt may each re-read it.
- **G4. No fairness control** beyond FIFO/round-robin, plus row shares weighted by draft confidence; no per-agent metrics.
- **G5. No pool or slot observability** in `/metrics` (pool free MiB, parks, drops, `room` ends, per-slot positions). `basalt_requests_finished_total{finished_reason}` does carry reasons (`basalt:serve/prometheus.py:198-200`). The load tool therefore cannot see pool pressure except through `ERR`/`finish_reason` and the engine log.
- **G6. Graph-per-composition churn:** one captured graph per (sessions, row counts) composition, most recent 128 kept (`batching.md:44-46`, `basalt:include/basalt/model/batch_driver.hpp:42`). Agents arriving and leaving at 16 to 32 slots make many compositions. Cost of capture is unmeasured. The reservation is `3 MiB x 128 = 384 MiB` whenever slots > 1 (`model.cpp:58-59`), **read**, a fixed pool deduction that single-slot pool numbers do not include.
- **G7. KV patches unproven under several sessions** (section 3).
- **G8. MoE expert union.** `batching.md:253-266` claims a batch is "close to free" when experts sit on the card and shows Hy4 and DeepSeek losing 11% (4 slots) to 31% (8 slots) when experts are in RAM (`:212-217`). Our 5090 build runs with spilled experts (`has_spill`, `basalt_experts_spilled`), so the Inkling cost curve is unknown. B5 measures it.
- **G9. Cancel is an engine-wide STOP** during prefill (above), unproven safe next to other requests.

## 3. KV formats under several sessions in one window
Question: is each format correct when several sessions share one batch window (segment table, per-session state, seal, checkpoints, rollback)? Answer from the patches: **correct by construction in every place read, demonstrated nowhere.**

### What isolates sessions (read)
- **Readers select their cache per segment.** nvfp4 d1 and d3 (`patch:0006:177-187`, `patch:0008:200-210`), k8v4 (`patch:0014:178-188`), kivi (`patch:0018:198-210`, including `k_open` and `k_meta`): `k_ptr = segmented ? a.seg.c[seg].k : a.k_cache`, same for `v`, ring and metadata, and the row range comes from `at.row0[seg]`.
- **Writers use the segment's cache.** kivi ring write in `prepare_kernel`: `open = b ? sc.k_open : a.k_open` (`patch:0017:163`); sliding-window rings and values through `sc` (`patch:0017:150-175`). `SegCaches` is filled per session with `k_open` and `k_meta` (`patch:0017:699`).
- **Open rings are per session and not shared.** Allocated and zero-filled per `VisitCache` (`patch:0017:544-545`), 512 KiB per full visit, 4 MiB per session (`docs/kv-kivi.md` item 7), counted in `session_bytes`.
- **The seal is per segment.** `kivi_seal_kernel` takes `seg = blockIdx.z`, derives `pos0`, row range and group range from the segment's own rows, and reads the segment's ring and writes its metadata and cells (`patch:0017:218-262`); the launch grid is `(ceil(max_seg_rows/128), 8 heads, nseg)` (`patch:0017:287`). Group state is a pure function of `pos[]`: no device counters, nothing to share (`docs/kv-kivi.md` decision 3).
- **Rollback needs no undo.** A rejected draft row is overwritten by the next window; a group sealed provisionally is re-sealed when its last row is rewritten (`docs/kv-kivi.md` decision 2). Per session, so a neighbour's rollback cannot touch it.
- **The prompt path is single-conversation by construction.** `attn_prepare` (unsegmented, uses `a.k_open`) is called only from the prompt path (`basalt:src/models/inkling2/prompt.cpp:735`); batch windows call `decode_prepare` (segment-aware, `basalt:src/models/inkling2/kernels/attn.cu:2064`). The shared 8 MiB `k_stage` is touched only by prompt chunks, which the engine runs one at a time (`batching.md:84-91`).
- **Window width vs ring size:** one session's window is at most 16 rows (`kDecodeRows`) and a batch round gives a slot at most 5 (`batch_plan.hpp:46`), against a 256-slot ring that must hold the open group plus the window (at most 128 + 16). Margin holds.

### Per-format verdict
| Format | Per-session state beyond K/V cells | Evidence for multi-session isolation | Tested on a device with several caches? | Format-specific multi-session risk |
|---|---|---|---|---|
| fp8 (reference) | none | Existing batching contract (`batching.md:270-280`), shipped | Basalt's own checks, not ours | none new |
| nvfp4 readers d1/d3 (patches 0006, 0008) | none (writer env `BASALT_NVFP4_WRITER` is process-global, read once) | Per-segment `k_ptr`/`v_ptr` (above) | No | R1 (test only used one cache), R6 (L2 read-ahead) |
| k8v4 (0013 to 0015) | none | `patch:0014:178-188`; parity "two batch segments" | Built; GPU parity run passed (`docs/kv-k8v4.md:65`), but see R1 | R1, R6 (read-ahead nulled for k8v4 full visits) |
| kivi5 / kivi5i4 (0016 to 0022) | open ring 4 MiB, group metadata (elastic), checkpoint open region | Per-segment ring, meta, seal (above) | No. The only GPU parity run (2026-11-29) failed one prompt case, fixed in 0022, never rerun | R1 to R5, R7, R8 |
| k5v4 (0020) | none (no groups, no ring) | Reader as above | No; it passed everything in the 2026-11-29 parity run | R1, R9 (no rollback or graph check) |

### Concrete risks
- **R1. The batch-segment parity checks do not test isolation.** Both parity fixtures build the two segments "over the same caches": `a.seg.c[0].k = a.seg.c[1].k = kc` (`patch:0015:320,341-342`; kivi `patch:0019:280,302-305` assigns the one `kc`, `vc`, `open`, `meta` to every segment). A reader that used segment 0's pointers for all segments would pass them. The only test with distinct per-session caches is `--diag-batch-check` (`basalt:include/basalt/model/batch_check.hpp:16-24`, sessions read the same prompt from different starts, `i*7` tokens apart), which has not been run with any of our formats. Mitigation: plan B1 and B2.
- **R2. Seal at a group boundary in a mixed batch.** Different sessions cross 128-token boundaries in the same window; the grid derives groups per segment from `pos[row0]` (`patch:0017:227-231`). Unit coverage is single-segment. Mitigation: B1 with prompts whose lengths put sessions at different offsets within a group (lengths `128k + 125..127`).
- **R3. Provisional seal plus rollback in a neighbour.** Safe by construction (per session ring). Risk is only a bug in the segment table composition (R1). Mitigation: B1 with speculation on.
- **R4. Checkpoint mount into a slot whose ring holds another conversation's rows.** Patch 0021 saves and restores the 128 open ring slots of the resume group (`patch:0021:28-29,185-194`). A park/restore into a different slot than the one it left, while other slots decode, has never run (`docs/kv-kivi.md` "Not verified"). Mitigation: B2 variant with parking forced by a small pool, and B4.
- **R5. Prompt chunk starting mid-group while other slots decode.** The 0022 fix reorders flush after attention and was never rerun on a GPU (`docs/kv-kivi-run-plan.md` step 1). Under concurrency every second request is a mid-group continuation (prefix reuse, turn 2). Gate: parity rerun first, then B1.
- **R6. mix_norm L2 read-ahead of older cells** takes segment tables per `batching.md:161-164`. For fp8 and nvfp4 full visits `mn.kv_k` is set; for kivi and k8v4 it is nulled (`docs/kv-kivi.md` "Reader, seal and graph notes"). The segmented read-ahead for nvfp4 under several sessions has not been exercised by us.
- **R7. Metadata array at pool edge.** `k_meta` is an elastic array with 32 B per backed position, so `P` backed positions cover exactly `floor(P/128)` groups (`docs/kv-kivi.md` decision 5). A slot's window is backed to `p + max_window` before the round (`session_engine.cpp:999`), which covers the group completed by the window; if `kv_back` is refused for a slot it sits the round out (`slot_ready`), so no write happens without backing. **Read, not tested.**
- **R8. Fixed costs scale with slots.** kivi adds 4 MiB per session (open rings), `kBatchRows * n_used * 4` bytes per visit per session (`model.cpp:115`), the drafter's per-session state (`dspark.cpp:323-332`), and 384 MiB of graph reservation above one slot. These come out of the pool before the KV; the 704,512-position kivi5 figure was measured at one slot.
- **R9. k5v4 has no rollback or graph check** (`docs/kv-kivi.md` "Not verified"); it has no open state, so its multi-session risk is R1 only.
- **R10. Diagnostic dumps are single-session.** `BASALT_KV_DUMP` (patch 0010) must be off during any batch run (it writes per-row dumps for one stream).

## 4. Load generator: `tools/inkling2-load/`
Stdlib Python 3 (developed on 3.13), runs on the Mac, talks to any OpenAI-style streaming endpoint (`POST /v1/chat/completions`, `stream: true`, `stream_options.include_usage`) and optionally `GET /metrics` (Prometheus) and `nvidia-smi`. Usage and field definitions: `tools/inkling2-load/README.md`. `./tools/inkling2-load/inkling2-load selftest` is the check.

- **Matrix** (`inkling2-load matrix`): 1x256Ki, 2x128Ki, 4x64Ki, 8x32Ki, 8x64Ki, 16x32Ki, 32x16Ki, and 8x128Ki only with `--include-conditional`. Total positions are printed per cell so a run can be compared with the engine's `KV pool` line.
- **Mixes:** `homog:struct|coding|reasoning|toolloop`, `hetero` (40/30/20/10 percent, every kind present from 4 agents), or `kind:weight,...`.
- **Workloads:** short structured extraction; repository-scale coding (pseudo-repository prefix of 60 percent of the context, a new task per turn, so turns 2+ exercise prefix reuse); long-context reasoning (numbered facts spread through 60 percent of the context, question per turn); tool-result re-injection (the conversation grows by the real previous reply plus a synthetic tool result until its fill budget, then restarts). Prompt text is deterministic from `(seed, run, agent)`; sizes are character estimates (`--chars-per-token`, `--calibrate` measures it through `usage.prompt_tokens`). The record keeps both estimated and actual prompt tokens.
- **Per request (raw JSONL):** submit and end times, TTFT, `queue_s` with its source, inter-chunk gaps `itl_ms` and optional per-chunk timestamps, completion time, TPOT, prompt/completion/cached tokens, finish reason, HTTP status, error kind, cancel plan and phase, server `timings` if sent, SSE keep-alive count.
- **Per cell:** p50/p95/p99 and max of TTFT, queue, ITL (pooled over requests), TPOT, completion; aggregate and per-agent tokens per second; Jain indices over per-agent throughput, decode rate and prefill rate; error and cancel counts by kind and phase; canary contamination check; server metrics headline (peak running and waiting, draft acceptance, prefix-cache hit rate, server TTFT mean); GPU summary from `nvidia-smi` samples (power mean/max, memory max, trapezoid energy estimate, J per generated token) or an explicit note that it was unavailable.
- **Limits stated, not hidden:** `queue_s` is only a queue time when the server sends a progress event at admission. Basalt's OpenAI stream sends a role chunk before a request has a slot (`basalt:serve/api/openai.py:61`), so with `--return-progress` (llama.cpp `prompt_progress`, `basalt:serve/api/openai.py:34-58`) `queue_s` ends at the first progress chunk, otherwise it is submit to first event and the summary says so. That `prompt_progress` first appears only after admission is **unverified**; check it in the first GPU window against `basalt_requests_waiting`. ITL is the gap between chunks that carry text; a chunk may hold several tokens, so ITL is per chunk and TPOT is the per-token figure. Without `usage` the token count falls back to the chunk count and the record says so.

### Selftest (ran on the Mac)
`./tools/inkling2-load/inkling2-load selftest`: 41 checks, all passed in about 5 s on each of three consecutive runs (Python 3.13.18, macOS). It covers percentile and Jain math, the matrix totals, deterministic distinct prompts and the tool-loop budget, Prometheus parsing, and end-to-end runs against the stub: a heterogeneous mix with session prefix hits and metrics scrape, a slot limit that queues requests, decode and prefill cancellation (the stub counts the disconnects), HTTP errors counted by kind, the contamination detector silent on a clean stub and firing on a leaking one, and an unreachable endpoint. The stub's timings are parameters, so no number it produces says anything about Inkling. The nvidia-smi path was not exercised (no GPU on the Mac): it is a plain `nvidia-smi --query-gpu` poll, local or through `ssh`, and reports "unavailable" when the binary is missing.

## 5. Order of work in a GPU window
All GPU commands run under the lease and never touch `qwen27b.service`; the orchestrator opens the window. Common variables (paths as in `docs/kv-kivi-run-plan.md` section 0, unverified today):
```
LOCK=/run/arcane-gpu/5090.lock
OUT=/home/celes/inkling-evidence/ws-b/$(date +%F)       # copy to results/YYYY-MM-DD-ws-b/ afterwards
PACK=/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt
BIN=<store path of a build with patches 0001..0022 and the tests: .#basalt-kivi-tests>/bin
BASALT_SRC=<a Basalt checkout at 6035661e, for tools/batch_identity.py and data/bench/inkling2>
LOAD=$REPO/tools/inkling2-load/inkling2-load
mkdir -p $OUT
```
Every engine start is `flock --exclusive --nonblock $LOCK ...` and every log gets the exit code appended. Run in this order, because each step trusts the one before:
1. **B0 parity rerun** (prerequisite, 10 min): `flock ... $BIN/inkling2_kv_nvfp4_parity --kivi --extended` as in `kv-kivi-run-plan.md` step 1, to confirm patch 0022 before anything else uses kivi5.
2. **B1 batch identity** (per KV format).
3. **B2 contamination** (per KV format, cache on and off).
4. **B3 cancellation.**
5. **B4 capacity accounting** (cheap: startup lines only; can run first if the window is short, it needs no requests).
6. **B6 load matrix** on the formats that passed B1 and B2.
7. **B5 expert profiling** (after the B6 baseline).

### B1. `batch_identity` per KV format with `--slots 1,2,4,8`
Purpose: every slot's greedy tokens, alone and together, equal a one-slot engine's, for each format (`basalt:docs/design/batching.md:131-133,291-293`; `basalt:tools/batch_identity.py:1-12`). This is the first test that runs our KV formats with distinct per-session caches (risk R1).

Prepare fixtures. The tool defaults to `data/bench` (`tools/batch_identity.py:123`), whose ids are another model's tokenization and only 19 to 98 tokens long; use the Inkling set and long cuts of `prefill.ids` (15,806 ids) so decode and prompt chunks cross group boundaries:
```
FIX=$OUT/fixtures; mkdir -p $FIX
P=$BASALT_SRC/data/bench/inkling2/prefill.ids
cut_ids() { tr ',' '\n' < $P | sed -n "$1,$2p" | paste -sd, - ; }
cut_ids 1     2557  > $FIX/conv.ids     # 2,557 ids: 2557 mod 128 = 125, so the first decode steps cross a group
cut_ids 3001  8193  > $FIX/struct.ids   # 5,193 ids: unaligned, a multi-chunk prompt with mid-group starts
cut_ids 9001  9100  > $FIX/prose.ids    # 100 ids: windowed/short read, below one group
```
Then per format (`fp8`, `nvfp4`, `k8v4`, `kivi5`, `kivi5i4`, `k5v4`), drafted and not:
```
for KV in fp8 nvfp4 k8v4 kivi5 kivi5i4 k5v4; do
  for SPEC in "" "--spec 1"; do          # "" = the default speculation, "--spec 1" = none
    TAG=$KV${SPEC:+-spec1}
    flock --exclusive --nonblock $LOCK python3 $BASALT_SRC/tools/batch_identity.py $BIN/basalt --model $PACK \
      --slots 1,2,4,8 --fixtures $FIX --tokens 512 --out $OUT/bi-$TAG.json --log-dir $OUT -- --kv $KV ${=SPEC} \
      2>&1 | tee $OUT/bi-$TAG.txt; echo "exit=${pipestatus[1]}" >> $OUT/bi-$TAG.txt
  done
done
```
Also the in-process conformance check, which compares solo and batched windows bitwise and reads the prompt from a different start per session, with positions crossing several 128-token boundaries:
```
for KV in fp8 nvfp4 k8v4 kivi5 kivi5i4 k5v4; do
  flock --exclusive --nonblock $LOCK $BIN/basalt --model $PACK --batch 4 --kv $KV --tokens-file $FIX/struct.ids --max-new 600 --diag-batch-check \
    2>&1 | tee $OUT/diag-batch-$KV.txt; echo "exit=${pipestatus[1]}" >> $OUT/diag-batch-$KV.txt
done
```
(`--max-new` is the number of steps, `basalt:src/program/generate/adapter.cpp:425-434`; check `--tokens-file` accepts a comma list in this build, `arguments.cpp:33`.)

**Pass:** `IDENTICAL` for every slot at every slot count, and `batch check: N windows compared, 0 differ: PASSED`. **Fail handling:** a DIFFERS line is a finding about the segment tables or the KV state for that format; do not loosen. The tool's output also gives aggregate tok/s per slot count, which is the first batching-speedup measurement (label it with the cards, power and the pool line; it is not a load-matrix result). `--spec 1` is no speculation; the default exercises DSpark drafts and rollback. Prefix reuse across slots does not occur here (each slot runs once), so B2 owns that.
Estimated time: a few minutes per format and slot count at 512 tokens; hypothesis, unmeasured.

### B2. Cross-session contamination, distinct secrets in distinct sessions, prefix cache on and off
Purpose: a reply must never carry another session's content. Detection is two-sided: the secret check (cheap, many requests) and a token-level identity check (exact).

1. **Secret probe** (load tool, `--canary`): each agent's system prompt carries `AGENT-SECRET-<12 hex>` unique to it and the final instruction asks for `CODE: <own secret>`. The tool flags any reply that contains a different agent's secret and any reply missing its own (`canary` block in the summary). Greedy decoding, session header per agent so slots keep their owners.
```
for KV in <formats that passed B1>; do
  for CACHE in on off; do
    # start the server under the lease with: --parallel 8 --kv $KV --max-context 65536, plus --prompt-cache 0 when CACHE=off
    # (the orchestrator's usual launch; flags per basalt:src/program/cli/help.cpp:89), then:
    $LOAD run --endpoint http://HOST:PORT --model inkling --cells 8x64Ki --mix homog:coding hetero --turns 6 --canary \
      --shared-prefix-chars 200000 --out $OUT/contam-$KV-$CACHE --run-id c1 --cooldown 5 --return-progress --gpu ssh:USER@HOST
  done
done
```
   With `--shared-prefix-chars` every agent's prompt starts with the same text and differs only after it: prefix reuse across agents is then possible, and the secret sits just after the shared part, which is the case where a prefix-cache or checkpoint bug would splice one agent's KV into another's. Run once also with `--parallel 8` and a deliberately small pool (`--max-context 262144`, as the pool line permits) so idle conversations are parked and restored in other slots (risk R4); confirm in the engine log that `idle conversation ... left VRAM` lines occurred (`session_engine.cpp:592-594`).
2. **Exact check:** after the secret probe, for each format take two requests `A` and `B` with different long unique prompts (the `struct.ids` and `conv.ids` fixtures), and run `A` alone at temperature 0 on a one-slot engine to get reference tokens, then run `A` and `B` concurrently (and `A` after a `B` that shares a long prefix with it: `B = prefix(A) + different tail`) on `--parallel 8`, cache on and off. `A`'s tokens must equal the alone run. This is `batch_identity.py` with prompts that share a prefix: build `$FIX/{conv,struct,prose}.ids` as `P[1..N]`, `P[1..N] + X`, `P[1..N] + Y` for `N` unaligned (for example 4,000 plus 7), and rerun B1's command with `--prompt-cache 6` and `--prompt-cache 0` after the `--`.
3. **Pass:** zero foreign secrets and zero missing codes in every cell; `A` identical in every configuration. **A single foreign secret is a stop-ship finding**; keep the raw `requests.jsonl` and the engine log. Cache-on cells must show `cached_tokens > 0` on later turns (otherwise the test did not exercise reuse; say so, do not call it a pass).

### B3. Cancellation during prefill and during speculative decoding
Purpose: a cancel ends exactly the cancelled request, frees its slot and KV, and leaves other requests' tokens unchanged.
1. **Prefill cancel while others decode.** Start 7 agents decoding long answers (`--mix homog:reasoning --max-tokens 1500`) on `--parallel 8`, and an 8th agent loop that submits a 128Ki-context prompt and closes the socket after 0.5 s to 5 s into its prefill. With the load tool: `--cells 8x64Ki --mix hetero --cancel-frac 0.3 --cancel-phase prefill --cancel-prefill-ms 2000`, then `--cancel-phase decode --cancel-decode-chunks 8` for speculative decoding (default speculation on; also once with `--extra-body '{"seed":1}'` so draft acceptance is fixed per request).
2. **What to read:** the cancelled requests' `cancel_phase` and `completion_s` (time to our close); engine log `KV pool` lines and `BDONE ... cancel` lines (slot freed); `basalt_requests_running` returning to the number of live agents; the **other agents' tokens**: run the same seed with `--cancel-frac 0` as control and compare each non-cancelled request's text (temperature 0) between the two runs (`--keep-text` stores each reply in `requests.jsonl`; use `--seed` and temperature 0 so the two runs ask identical prompts). A differing non-cancelled request is the shared-STOP hazard (gap G9).
3. **Cancel latency in prefill:** from our close to the server freeing the slot, read from the engine log timestamps; compare with one prompt chunk. Report both.
4. Also cancel a request while it waits for a slot or for KV room (`BWAIT`): start 9 agents on `--parallel 8`.

**Pass:** every cancelled request ends as `cancelled` within one window or chunk of the close; the freed slot admits the next request; no non-cancelled request changes its tokens; pool free MiB after the run equals before (engine log).

### B4. Capacity accounting: generated tokens, speculative state, allocator overhead
Rule: no extrapolation from single-slot pool numbers. For each KV format and each planned `--slots N` (1, 2, 4, 8, 16, 32, and 64 once), read the pool from a real start:
```
for KV in fp8 nvfp4 k8v4 kivi5 kivi5i4 k5v4; do for N in 1 2 4 8 16 32; do
  printf 'QUIT\n' | flock --exclusive --nonblock $LOCK $BIN/basalt --serve --model $PACK --gpu 0 --max-context 1048576 --kv $KV --batch $N --ppl-out /dev/null 2>&1 \
    | grep -E 'card plan|KV pool|ERR|rror|needs a KV pool' | tee $OUT/cap-$KV-slots$N.txt
done; done
```
Record, per start: the pool MiB, `E*N positions across the N slots`, `E a slot when all are full`, `one slot can reach R` (`model.cpp:590-594`), and the start error text when `--max-context C with N slots needs a KV pool of X MiB` refuses (`model.cpp:461-466`). Then account every deduction instead of assuming it:
- **Per-slot fixed costs** (read from `session_bytes`, `dspark_session_bytes`): kivi open ring 4 MiB per slot, SWA window caches, convolution rings, `kBatchRows * n_used * 4` per visit, drafter rings. Derive per-slot bytes as `(free_after_weights - pool_MiB(N)) / N` differences between consecutive N, and compare with the sum of the source formulas. A mismatch is an unaccounted allocator overhead and a finding.
- **Graph reservation**: `3 MiB x 128` above one slot (`model.cpp:58-59`); check against the N=1 to N=2 step.
- **Generated tokens count against the pool.** The pool backs positions as the conversation grows: prompt plus every generated token plus speculative rows (`want = p + max_window`, `session_engine.cpp:999`). A request with a 60,000-token prompt and `max_tokens 8192` needs 68,192 positions, not 60,000. The load tool's cells set prompt fill to 60 percent of the context plus `max_tokens` so each agent stays inside its stated context; admission arithmetic for a deployment must use `prompt + max_tokens + max_window`.
- **Speculative state:** DSpark drafter K/V for full layers is in the pool per position (`dspark_pool_bytes`, `model.cpp:446`), so it grows with context, not with slots; its per-session fixed part is in `dspark_session_bytes`. Read both from two starts with `--spec 1` and the default.
- **Allocator overhead:** granule rounding (`vmm::granularity`, each elastic grow maps one granule per cache, `model.cpp:573-576`). Measure actual KV pool occupancy while the load runs: `nvidia-smi` memory used (the tool samples it) minus the memory at idle after load, against positions held by running requests (`KV pool %.0f of %.0f MiB free, this slot backs %lld positions`, `session.cpp:1295-1300`, emitted at park events). Report the difference as overhead.
- **Fill test:** at each `--slots N` that passes B1, fill all N slots to `E` positions with the load tool (`--fill` set to `E / ctx`) and confirm no `room` finish; then push one slot past `E` with the others idle and confirm it reaches `R`. This measures the guarantee gap (G2) instead of assuming it.

Output: a table `format x slots -> pool positions, E, R, per-slot MiB, fixed MiB` in `$OUT/capacity.md`, with the commands' raw lines in `$OUT`. Only these numbers may be used to decide which matrix cells fit.

### B5. MoE expert-reuse profiling with `--expert-profile`
`--expert-profile P` places the experts in a profile at start; `--expert-profile-save P` writes, on `QUIT` and every `--expert-profile-save-every` minutes, the experts in VRAM and the routing counted since the start, in the `data/profiles` format (`basalt:src/program/cli/help.cpp:20-21,176-181`, shipped `inkling2-24x128.prof`: 24 layers, 128 experts). The engine also prints per-expert routed counts in an `XMAP <total> <homes> <routed,...>` console line and per-slot accepted/offered tallies (`basalt:src/program/serve/commands.cpp:40-44`, `console_stats.hpp:94-122`). Questions: how many distinct experts do N sessions touch per round against N rows of one session (the model in `batching.md:253-266` is an arithmetic estimate: 8, 15.5, 29, 51 of 128 at 1, 2, 4, 8 independent rows), how much do the sessions' popular sets overlap, and what that costs in spilled-expert traffic.
1. **Popularity per workload.** For each of struct, coding, reasoning, toolloop (`--mix homog:K`, one agent, `--cells 1x256Ki` with a smaller fill to bound time, `--turns 6`): start the server with `--expert-profile-save $OUT/prof-K.prof` and `--expert-profile-save-every 0`, run the load, `QUIT`. Compute pairwise overlap of the top-N experts per layer (N = 16, 32, 64) between workload kinds, and between the profile from one agent and the profile from eight agents of the same kind (CPU, Python over the files; the format is the one in `data/profiles`, read `basalt:src/models/inkling2/expert_map.hpp` for the loader).
2. **Expert traffic against slots at fixed placement.** With one fixed placement (`--expert-profile $OUT/prof-hetero.prof`, `--expert-cache` pinned to the same value in every run so the tier does not adapt between runs), run the hetero mix at 1, 2, 4, 8, 16 agents, same total rows where possible. Read `basalt_experts_spilled`, `basalt_decode_tokens_per_second`, `XMAP` deltas and `ExpertCounts` hits and lookups (`adapter.hpp:254`; `session.cpp:1307-1310`), and the aggregate tok/s from the load tool. The comparison that tests the doc's claim is 4 slots x 1 row against 1 slot x 4 rows (`--spec` window of 4): same rows per pass, different sessions.
3. **Gap to close first (G8):** no counter exists for distinct experts per window. A routed-counts diff between two `XMAP` lines gives popularity, not the per-pass union. If the window shows the union matters, a small instrumentation patch (`heat_tally_` already collects routed ids per session, `session.cpp:416-480`) should log distinct experts per pass; that is a new patch, not part of this deliverable.
4. **Reading the result:** the batching doc's own data (`batching.md:212-217`) shows 11 percent loss at 4 slots and 31 percent at 8 for models whose experts sit in RAM; any Inkling number is compared with a one-slot baseline of the **same** build, placement and `--expert-cache`, never with a figure from another model.

### B6. The load matrix run (after B1 to B4 pass for the format)
```
$LOAD matrix
$LOAD run --endpoint http://HOST:PORT --model inkling --cells 1x256Ki 2x128Ki 4x64Ki 8x32Ki --mix homog:coding hetero \
  --turns 4 --calibrate --canary --return-progress --gpu ssh:USER@HOST --gpu-interval 1 --out $OUT/load --run-id $(date +%F)-$KV --cooldown 20
$LOAD run ... --cells 8x64Ki 16x32Ki 32x16Ki ...       # only if the capacity table (B4) says the pool holds them
$LOAD run ... --cells 8x128Ki --include-conditional    # only if B4 shows a pool of at least 1,048,576 positions
```
The server for a cell is started with `--parallel` equal to the cell's agent count (a different start per row of the matrix; the start line and `KV pool` line go into the cell's directory by hand). Run the homogeneous mixes `homog:struct`, `homog:coding`, `homog:reasoning`, `homog:toolloop` on 8x32Ki and 16x32Ki as well. Add cancels (`--cancel-frac 0.1`) only in a separate pass, so cancellation does not change the baseline. Power: also run `nvidia-smi` on the host during the window if the ssh poll is too coarse. Every run keeps `requests.jsonl`, `metrics.jsonl`, `gpu.jsonl`, `summary.json` and `summary.md` per cell.

## 6. Ledger update (for the orchestrator to merge into `docs/execution-ledger.md`)
Replace the P3-1 row's "Not yet established" tail and statuses with the following, and add the rows below. Nothing here is a measurement.

**P3-1 (revised):** DONE (CPU read, deeper). Corrections to the first read: window cap is 320 rows (not 128); `serve/parking.py` is model-level, conversation parking is `pool_park`; `--slot-full-context` does not exist for Inkling at the pin; `BYIELD` and chunk-interleaved prefill exist only in qwen4exp. Capability table and gap list G1 to G9 in `docs/ws-b-concurrency.md` section 2. Principal gaps: prefill stalls decode (inferred), no per-request context guarantee (`room` ends the newest request), cross-slot prefix reuse is not live, no fairness control or pool metrics. KV patch audit in section 3: segment-aware readers, seal and rings are per session by construction; the batch-invariance parity tests use one shared cache for both segments (`patch:0015:341-342`, `patch:0019:302-305`), so isolation is **not demonstrated**; risks R1 to R10. Artifact: `docs/ws-b-concurrency.md`.

| WP | Task | Status | Depends | Artifact |
|---|---|---|---|---|
| P3-2 | Load generator for the matrix | DONE (CPU). `tools/inkling2-load/`, selftest 41/41 on the Mac against a stub; stub timings are not measurements. First real use needs a GPU window and the server's `/metrics`. | none | `tools/inkling2-load/README.md`, selftest output in the commit message |
| P3-1a | GPU: B0 parity rerun after patch 0022, then B1 `batch_identity` and `--diag-batch-check` per KV format at `--slots 1,2,4,8` | BLOCKED on a window and the lease | window | plan `ws-b-concurrency.md` B0, B1 |
| P3-1b | GPU: B2 contamination, cache on and off, secrets and exact-token check | BLOCKED on P3-1a for each format | P3-1a | B2 |
| P3-1c | GPU: B3 cancellation in prefill and speculative decode | BLOCKED | P3-1a | B3 |
| P3-1d | GPU: B4 capacity accounting per KV format and slot count (startup lines only) | READY for a short window, no requests needed | window | B4 |
| P3-3 | Measure the matrix | BLOCKED on P3-1a, P3-1d, P2-1 | as stated | B6 |
| P3-4 | Expert-reuse profiling | BLOCKED on P3-3 baseline | P3-3 | B5, gap G8 |
| P3-5 | Implement missing capabilities | OPEN, prioritised: G1 (decode stall during prefill), G2 (context guarantee or projected-need admission), G5 (pool and slot metrics), G3 (cross-agent prefix sharing), G4 (fairness) | P3-3 shows which matter | gap list |

Also add the decision log line: `2026-11-29 | next | Workstream B: capability table with file:line, KV multi-session audit (isolation by construction, not demonstrated; parity tests share one cache across segments), tools/inkling2-load with selftest, GPU run plans B0 to B6.`

## 7. Not verified
Everything dynamic: every capability marked inferred, all KV behaviour under several sessions, the cost of a prefill stall, graph-capture churn, park and restore time, prefix reuse across agents with default flags, expert-union cost, `prompt_progress` timing, the nvidia-smi path of the load tool, and every capacity number for more than one slot. The load tool was run only against its stub. The fixture cut commands in B1 and the `--tokens-file` format were not executed; check them before the window (CPU, a minute).
