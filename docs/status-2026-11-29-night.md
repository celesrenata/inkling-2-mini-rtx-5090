# Project Inkling: progress report for the orchestrating model (2026-11-29 ~21:20 PST)

Supersedes `docs/status-2026-11-29-evening.md`. Detailed evidence: `docs/execution-ledger.md` (last four sections), runbook `docs/canary-stage1.md`.

## 1. Current production state
- **Inkling 2 Mini is the 5090 engine.** Unit `inkling2-rtx.service` on esnixi (192.168.133.3), loopback 18081, tunnel proxy `omniroute-inkling-proxy` on 192.168.133.3:18081. Started at boot (`my.engines.inkling2Native.bootEngine = "inkling"`). `qwen27b.service` is installed but stopped (rollback). The user decided this at 21:08: Inkling replaces Qwen; it is no longer an opt-in canary.
- **Configuration (frozen):** official NVFP4/MXFP8 pack at `/var/lib/vllm/models/Inkling-2-Mini-NVFP4-MX8.basalt`; NVFP4 KV, writer f6, reader d1; DSpark on; FP8 prompt attention (`promptAttention = "f16"` is the diagnostic fallback); 4 slots x 163,840 positions (prompt plus reply); prompt quantum 4,096; parking (0026) off; model id `inkling-2-mini`. Build: flake attr `inkling2-candidate` = pinned Basalt `6035661e` + patches 0001-0006, 0010-0029, 0201. FP8 KV profile `fp8-4x120k` stays the conservative alternative.
- **OmniRoute (k8s, https://omniroute.celestium.life):** image `registry.celestium.life/library/omniroute:3.8.52-inkling-3b9424d5f`, 3/3 pods. Adds the `inkling` provider (window discovered from `meta.n_ctx`), the strict capacity policy (unknown window 503, output above room 400, permitted clamp with `X-OmniRoute-Allow-Output-Clamp: true` and `X-OmniRoute-Output-Clamped` / `-Effective-Max-Tokens` headers, clamp margin max(1024, 10% of input)), and fallback headers (`X-OmniRoute-Fallback`, `-Requested-Model`, `-Served-Model`, `-Fallback-Reason`). Source pushed to `celesrenata/OmniRoute` `release/v3.8.52` (`2c3e5e5f8`).
- **Routing:** Inkling connection `5db4fd17-c08c-4d8d-b61c-8104eae3f7ad` (provider `inkling`), Qwen connection `e9bd13fb-c6b6-4c18-b42f-3395266348ce` (provider `vllm`). Exactly one is active, set by the switch. Ten combos list `inkling/inkling-2-mini` first and Qwen second: `local/esnixi`, `pool/tier1/{code,tester,reviewer,long,research,fast,tiny,any,frontier}`; their published window is 163,840. `hybrid/*` reach them through combo-refs and publish 128,000. `experimental/inkling` and `experimental/inkling-code` are single-leg Inkling routes.
- **Switching:** `inkling2-engine-switch status | switch qwen | switch inkling | rollback` on esnixi (root). Drain-first: routing off, wait for running+waiting = 0 (default 900 s, then BLOCKED and nothing stopped), stop, verify the lease `/run/arcane-gpu/5090.lock` is free, start, verify health and `/v1/models` identity, routing on, restore the previous engine on any failure. Measured about 13-16 s each way, four routed round trips so far.

## 2. Work completed this phase
| Item | Result | Evidence |
|---|---|---|
| P0 long-context loops | Cause found: Inkling's budget close (`<|end_message|>`) ends only the block and the server set `budget = None`, so a thinking block the model reopened was unbounded (empty answer, cap used). Patch 0027 re-closes a reopened block and opens the answer block itself; counter `basalt_server_events_total{event="thinking_reopened_closed"}` | Reproduced and fixed on a mock; on the real model the guard fired once in P3 after the model reopened thinking |
| P1 prefix-cache telemetry | Patches 0028 (engine lines: lookup, checkpoint kept/evicted, slot displaced, invalidated) and 0029 (content-free ideal-vs-observed ledger with loss reasons; `basalt_prefix_*`, `basalt_cache_*` on `/metrics`) | 11 unit tests; parsed live on the real engine |
| P2 integration | NixOS module (profiles, promptAttention, switch, HOME, alias, model outside /home), host wiring, OmniRoute provider/policy/combos, Menagerie route windows and a CLI OpenAI-compatible provider | `checks.module-eval`; OmniRoute focused suites 2,467/2,469 (2 pre-existing); Menagerie `omniroute.spec.ts` 54 pass |
| P3 targeted screen (40 min) | 0 empty length-ended replies in all stages: S1 greedy 11/14, S1b no speculation identical finishes and score, S2 server-default sampling 10/14, S3 270 tool-call items 85.9% (32K 88.8, 64K 84.8, 128K 75.0 on n=20) | `results/2026-11-29-p3-screen/` |
| P4 switch and rollback | Real services, with and without routing | ledger |
| P6 milestone | First genuine Menagerie coding task on Inkling through OmniRoute: tests for `iq.runner.only_hashes` in a disposable worktree; 1 new file, 4 tests, independently rerun and passing, no other file touched; 14 s, 10 requests | `.worktrees/canary-task-1`, ledger |

## 3. What is not established (do not overstate)
- **Formal qualification has not been run.** Inkling replaced Qwen on the user's decision, backed by a targeted screen and one real task, not by the pre-registered three-seed SAP (`docs/quality.md`). Non-inferiority vs Qwen is not shown. Gates and the plan are unchanged.
- **0027 is not proven to fix all five original loops.** The current build takes different greedy paths; 12 of 14 transition items no longer reach the thinking budget, so the screen was not a like-for-like before/after.
- **Speculative vs non-speculative token identity across the transition was not compared** (only finishes, scores and event counts agree).
- **No GPU parity run on the combined build** (FP8 prompt attention with f6 and 0023-0029 together).
- **Not tested live:** queueing under load, a blocked drain under real load, a lease held by a foreign process, OmniRoute fallback behaviour on a mid-stream Inkling failure.

## 4. Known risks and gaps
1. **Clients that call port 8010 directly** (Qwen) get connection refused while Inkling serves.
2. **If Inkling crashes repeatedly,** the pools fall to their secondary legs (local GGUF Qwen on gremlin-1, DS4 on stabulous), not to the 5090 Qwen; the switch is manual. Cloud legs inside `hybrid/*` can be reached and cost money.
3. **Window:** 163,840 is the slot total. A long agent conversation now fails earlier than on Qwen (262,144). Menagerie budgets against the published windows; the static map in `menagerie/src/api/providers/omniroute.ts` still lists 262,144 for some routes, superseded only when the published catalog is cached.
4. **Prefix reuse gap, first lead:** on the real task reuse was 70.7% vs an ideal of 80.5%. Each agent turn's prompt diverged from the slot's held conversation before its end, and the only checkpoint was at the system prompt (14,292 tokens), so every turn re-read from there. Attributed as `checkpoint_gap` in 0029. Likely remedy: a checkpoint near the end of each turn's stable prefix, or tracking what Menagerie rewrites in the last turn. Not yet investigated.
5. **`sync-models` on a `vllm` connection replaces the provider-wide model list** (it dropped Qwen's model once for about 2.5 min). The Inkling connection now uses its own `inkling` provider; do not sync the Qwen connection's provider from another vllm connection.
6. **One `end=error` in the last 30 min** of the engine journal: the pre-fix clamp request (prompt plus clamp above the window), from my own probe. Not a production failure.
7. **Host flake input** `inkling2` is `git+file:///home/celes/inkling-repo-p2` (unlocked) until the repo is published.

## 5. Repositories and publication
- `inkling-2-mini-rtx-5090`: local `main` `926a7a8`, 81 commits ahead of origin, not pushed (publication review in section 12 of the brief still to do: credentials, private request content, conversation histories, artifact sizes, licensing; sanitized replay data stays on the host).
- `OmniRoute` (`celesrenata/OmniRoute`): `release/v3.8.52` pushed with the Inkling commits and the clamp fix; local branch `deploy/inkling-on-19277e3cc` = release tip + the three `feat/skill-content-audit` commits that were already running (that is what is deployed); manifest backups on 192.168.42.254 `~/sources/kube/omniroute/omniroute.yaml.bak-*-pre-inkling*`.
- `menagerie`: local branch `feat/inkling-experimental-route` (2 commits: route windows, CLI provider) on `feat/headless-task-engine`; not pushed.
- `nix-flakes-refactored` on esnixi: uncommitted edits (the user's and mine together) are live; backup of the three files I edited at `/root/nfr-backup-1911`; host patch copy in `docs/nix-flakes-refactored-integration.patch` (needs refreshing for `bootEngine`).
- OmniRoute combo backups on esnixi: `/root/combos-backup-20261129-205500.json` (before repointing), `/root/combos-backup-*-pre-window.json`.

## 6. Rollback
- Engine: `ssh root@192.168.133.3 inkling2-engine-switch switch qwen` (routes follow); for the boot default set `my.engines.inkling2Native.bootEngine = "qwen"` and rebuild.
- OmniRoute image: set `image:` back to `3.8.52-mcp-anykey-19277e3cc` in `~/sources/kube/omniroute/omniroute.yaml` on 192.168.42.254 and `kubectl apply -k .`.
- Routes: restore combo models from `/root/combos-backup-20261129-205500.json`.
- Immediate rollback triggers: cross-session contamination, cache corruption, reproducible incorrect speculative execution, uncontrolled OOM, GPU reset or persistent driver failure, repeated engine crashes, systematic invalid tool behaviour, failure to preserve user work during a switch. Ordinary wrong answers are quality records.

## 7. Recommended next actions (in order)
1. Run real Menagerie work on the pool routes and collect per-task evidence (task success, tests, tool-call validity, corrective iterations, tokens, reuse, TTFT, completion time, GPU time and energy, truncation, engine and admission failures). Compare with Qwen only on selected representative tasks.
2. Investigate the `checkpoint_gap` reuse loss from item 4.4 with the live telemetry; no synthetic replay.
3. Decide crash behaviour: keep manual switching, or add the 5090 Qwen as an automatic fallback (it cannot run alongside Inkling; any automatic switch would need the drain-first protocol and is currently out of scope).
4. Publication review of the Inkling repo and Menagerie branch, then push on authorization; repoint the host flake input to GitHub and lock it.
5. GPU parity of the combined build in a quiet window.
6. Formal three-seed qualification when a promotion decision needs it.
