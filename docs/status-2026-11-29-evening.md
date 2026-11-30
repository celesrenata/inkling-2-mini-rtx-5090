# Project Inkling Phase II: context dump (2026-11-29 ~17:20 PST)

Repo `celesrenata/inkling-2-mini-rtx-5090`, branch main, HEAD `ec2ff9c` (local; ~60 commits ahead of origin, not pushed). Authoritative tracker: `docs/execution-ledger.md` (sections 7-8 and later entries carry everything below with artifact paths). GPU host esnixi `192.168.133.3` (RTX 5090, 125 GB RAM), root ssh available; `qwen27b.service` (production Qwen, port 8010) is **running** again; lease `/run/arcane-gpu/5090.lock`.

## 1. Decisions in force
- **KV format: NVFP4 with writer f6** (lead, chosen). fp8 = conservative fallback (lower capacity). kivi5i4 = challenger (screen passed all gates; no further work planned). kivi5 deprioritized. KV-format research closed. Speculation (DSpark) stays on.
- Gates (user-approved): G1 5, G2 10, G3 10/10, G4 KLD; T 2.0, S 5.0, U 5.0, A 5.0 pp, one-sided 95%, tri-state. Pre-registered SAP for Inkling vs Qwen in `docs/quality.md` (3 qualification seeds 2000-2002, pooled, code-edit clustered by task; `inkling2-quality pool` exists).
- OmniRoute: no guessed context window, no silent output clamp (headers on permitted clamp), fallback headers; Inkling port **18081**, loopback.
- Residential GPU policy: bounded experiments, no soaks; user wants less testing, more engineering.

## 2. Build in use
Basalt pin `6035661e` + patches 0001-0006, 0010-0026 (`nix/kivi.nix`, attr `basalt-kivi-tests`), store `/nix/store/w9cif01qy9fqarvc867b237kksb123la-basalt-inkling2-kivi-tests-0.5.7`. Pack `/home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt`. Env `BASALT_NVFP4_WRITER=f6 BASALT_NVFP4_READER=d1`.
Our patches this phase:
- **0023** checkpoints save whole sliding-window rings under nvfp4/k8v4/kivi (fixes DC-1: cached prefix gave different tokens than cold reads; root cause `running_state` used full-visit row size 80 B for 128 B E4M3 ring rows). Verified identical.
- **0024** chat completions return `code: context_length_exceeded` on overflow. Verified (mock engine).
- **0025** `BASALT_PROMPT_QUANTUM`: batch admission reads prompt in pieces, running slots' rounds between pieces (fixes prefill stall). Verified.
- **0026** park a slot's conversation when a non-continuing request takes the slot. Exact, but **no reuse gain** and worse tail latency; left in tree, parking off by default.

## 3. Measured results (all artifacts under `results/`)
- **full3 (cold prompts):** NVFP4 f6 vs fp8 PASS (crossfile -5 pp, 9 worse/3 better: decoy picks; shared weakness of compressed formats). kivi5i4 screen: all gates pass (validity n 295/300). FP8 prompt attention vs f16 PASS, 14% faster.
- **B-series NVFP4 f6:** B0 parity pass; B4 capacity: 4 slots x 163,840 fit exactly (fp8 only ~124,928/slot); spec costs ~34% of pool; B1 batch identity identical 1-8 slots; B2 no cross-session leakage (128/128).
- **Concurrency (0024 build, quantum off):** 4x128K 8/8 ok TTFT p50 25.9 s; burst 10 ok. **With 0025 quantum 4096:** decoder max gap during 282K-char prefill 5.88 s -> 0.41 s; 4x128K TTFT p50 27.7 -> 19.0 s (-31%), agg decode -3%; tokens identical.
- **Qwen screening (live service, full3 items seed 1234, greedy, effort low):** NVFP4 f6 INCONCLUSIVE, no demonstrated regression: G1 +0.24 pp; crossfile 92.5 vs Qwen 89.2; needle 97.9 vs 93.8; toolcall 89.0 vs 91.0 (S INCONCLUSIVE, lower -7.6); codeedit 96.7 vs 100; truncation 1.3% vs 0% (T INCONCLUSIVE, upper +2.26). Gate A +15.9 pp is Qwen writing prose before tool calls (style, not quality). Qwen ~1.2x slower per item.
- **Truncation cause:** Inkling's 5 length-ended replies are greedy loops at 64-137K after the server closes thinking at its 9,216-token budget (effort low, `--answer-room auto`). Harness now stores reasoning tail of such replies.
- **DSpark:** acceptance median 78%, 4.55 tok/window, ~440-516 tok/s single stream on real tasks.
- **Prefix reuse (sanitized OmniRoute replay of 2026-11-25, local only):** 30-min window 39.6% = window ideal 39.3% (Qwen 45.7% warm). Day ideal exact-prefix >= 55.5%, Qwen 58.7% -> **the 85% target is unreachable by exact-prefix reuse; proposed target: within 3 pp of day-level ideal on a >=2 h replay** (user not yet confirmed). 120-min replay: 37.9% (no parking), 37.7% (0026 parking) vs ideal 46.8%: ~9 pp retention gap, cause unknown (engine park/restore lines hidden by serve.server). LRU sim: 6 states 50.3% -> 64 states 55.2% (day).
- **Click corpus (D-6):** pallets/click 8.5.1 `cf19179e`, BSD-3-Clause, vendored opt-in; 18 package-level code-edit tasks (`click1` profile); NVFP4 f6 36/36 named and locate modes (ceiling; not discriminating; unintended edits 5/36).

## 4. Integration (CPU, not deployed)
- OmniRoute branch `inkling-provider-profile` in `/tmp/inkling-ws-c/OmniRoute` (3 commits on release/v3.8.52; copy `docs/ws-c-omniroute-inkling.patch`): inkling provider (meta.n_ctx discovery), strict capacity policy (`OMNIROUTE_STRICT_CAPACITY_PROVIDERS`, default inkling): 503 `context_window_unknown`, 400 `output_exceeds_capacity`, `X-OmniRoute-Allow-Output-Clamp` + requested/effective/clamped headers; fallback headers (Fallback, Requested-Model, Served-Model, Fallback-Reason). Tests 3,252/3,254 pass (2 pre-existing failures). Not pushed.
- NixOS `services.inkling2-rtx`: port 18081, `profile = "nvfp4f6-4x160k" | "fp8-4x120k"`, `promptQuantum` default 4096, `conversationCacheMiB` default 0; `checks.module-eval` passes. Model must live outside /home (ProtectHome). Never applied to host config.
- Protocol (source-verified): reasoning_effort high ok; usage always on final chunk (OmniRoute compatible); streaming tool-call deltas OpenAI-shaped; finish stop/length/tool_calls; session headers x-session-id etc. honored, OmniRoute forwards none (low value: admission is prompt-matched).
- Menagerie adapter: not built (CLI unreleased); canary needs only the OmniRoute profile.

## 5. Open items / next options
1. Qualification vs Qwen to resolve S and T: full SAP (3 seeds x 2 models, ~4 h GPU) or targeted toolcall + truncation with client-default sampling (~1.5 h).
2. Retention gap (~9 pp over 2 h): one replay with engine stderr captured to see displacement/eviction/restore fallbacks (~1 h), or deprioritize.
3. Stage-1 opt-in canary: deploy OmniRoute branch + enable `services.inkling2-rtx` profile on esnixi with Qwen<->Inkling lease switching and rollback (needs user authorization).
4. Smaller: `--thinking-loop-tokens` / sampling for long-context loops; restore precheck compares against full ring capacity (short conversations re-read, benign); crossfile decoy weakness (mixed-precision recent/sink window as follow-up idea); harder Click variant; push repo commits.
5. Frozen: NVFP4-key research, IQ3_S, PCIe KV streaming, E2M1 variants, 32-agent, native 1M context.

## 6. Pitfalls learned
- Host evidence dir is root-owned; run GPU jobs via `ssh root@... systemd-run` with explicit PATH; flock the lease.
- `BASALT_KV_DUMP` is invalid for warm (cache-hit) reads; generate-mode and serve-mode dumps are not comparable.
- serve.server swallows engine stderr; per-request engine lines need `--request-lines`, park/restore lines are not exposed.
- compare-models refuses KLD entries and unpaired items; strip KLD and 256K items for Qwen comparisons.
- Sanitized replay data and per-request results must stay on the host (`~/inkling-workload-private`, 0700).
