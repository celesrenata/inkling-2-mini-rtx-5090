# Stage-1 opt-in canary: readiness, operation, rollback

Status 2026-11-29 (CPU side complete, nothing deployed, nothing pushed). Stage-1 activation needs the user's explicit authorization.

## What the canary is
- Engine: the frozen candidate, `nix build .#inkling2-candidate` (patches 0001-0006, 0010-0029, 0201; `nix/kivi.nix` attr `basalt-candidate`). Official native NVFP4/MXFP8 pack, NVFP4 KV, writer f6, reader d1, DSpark on, FP8 prompt attention (`promptAttention = "f16"` is the diagnostic switch), 4 slots x 163,840 positions (prompt plus reply), prompt quantum 4,096, parking off, loopback 18081. FP8 KV profile `fp8-4x120k` stays the conservative alternative.
- Route: OmniRoute `experimental/inkling` and `experimental/inkling-code` (one leg each, `scripts/inkling/experimental-combos.json` on branch `inkling-provider-profile`). No `hybrid/*` or `pool/*` route contains Inkling. Menagerie reaches it by naming the route in a profile (branch `feat/inkling-experimental-route`: the route's 163,840 window is published to context budgeting).
- Window semantics: 163,840 is the slot total. The strict policy (`open-sse/services/capacityPolicy.ts`) refuses an unknown window (503 `context_window_unknown`) and an output limit above the room left (400 `output_exceeds_capacity`); a clamp happens only with `X-OmniRoute-Allow-Output-Clamp: true` and is reported in `X-OmniRoute-Requested-Max-Tokens`, `-Effective-Max-Tokens`, `-Output-Clamped`. Configured maximum (`meta.n_ctx`) is not currently available capacity: with all four slots full the pool is exactly 4 x 163,840 (B4), and a request that does not fit waits in the engine queue or is refused with `context_length_exceeded` (patch 0024).
- Fallback: a fallback leg is a combo member and is explicit; a committed stream is never restarted elsewhere; `X-OmniRoute-Fallback`, `-Requested-Model`, `-Served-Model`, `-Fallback-Reason` name what happened. No fallback ever switches engines.

## Pieces and where they live
| Piece | Where | Verified how |
|---|---|---|
| Thinking-reopen fix | patch 0027 | mock: reproduced (empty answer) then fixed; 4 Inkling budget tests; full serve suite unchanged (same 31 environment failures before and after) |
| Cache event lines | patch 0028 (C++ log lines) | builds with `ctest -L cpu` on the host |
| Prefix ledger and counters | patch 0029 | 10 unit tests incl. a request through the handlers to `/metrics` |
| Candidate package | `nix/kivi.nix`, `flake.nix` (`inkling2-candidate`) | host build, `module-eval` check |
| NixOS module | `nix/module.nix`: `promptAttention`, `switch.*`, model outside /home | `checks.module-eval` (asserts the f16 option, the switch tool, /home refusal, key file pairing) |
| Engine switch | `tools/inkling2-gpu/engine-switch.sh` (+ `test_engine_switch.sh`, 14 checks with stubs) | stubbed CPU test; not run against the services |
| Host wiring | `docs/nix-flakes-refactored-integration.patch` (applies clean to the host checkout, not applied) | `git apply --check` |
| Screening run | `tools/inkling2-quality/campaign-p3-screen.sh`, `fixtures/p0-thinking-transition.json` | `bash -n`, harness dry run; not run |
| OmniRoute combos | `scripts/inkling/` on `inkling-provider-profile` | schema test |

## Switch protocol (explicit, never automatic)
`inkling2-engine-switch status | switch inkling | switch qwen | rollback`. It turns OmniRoute routing off for the outgoing engine, waits for running+waiting requests to reach zero (`--drain-timeout`, default 900 s; when it expires it restores routing, stops nothing and exits 4), stops the unit, checks that `/run/arcane-gpu/5090.lock` is free, starts the other unit (health plus `/v1/models` identity), turns routing on, and on any failure from the stop onward stops the incoming unit and restores the previous engine. Qwen remains the boot engine; the Inkling unit has no `wantedBy`.
Not covered: a client that talks to port 8010 directly can still send a request between the drain check and the stop. The window is the length of one `systemctl stop`; use the switch while no direct client is active, or point direct clients at OmniRoute.

## Telemetry (`/metrics`, Prometheus text)
- `basalt_prefix_requests_total`, `_prompt_tokens_total`, `_reused_tokens_total`, `_ideal_tokens_total{bound=unbounded|capacity}`, `_outcomes_total{outcome=hit|miss|no_prefix}`, `_lost_tokens_total{reason=capacity|restore_failure|incompatible|slot_displaced|scheduler|checkpoint_gap|unattributed}`, `_session_requests_total{session=same|other|none}`, `_ledger_blocks`, `_capacity_tokens`.
- `basalt_cache_lookups_total{source=none|live|checkpoint|slot|slot_checkpoint|ram|disk}`, `basalt_cache_engine_events_total{event=...}` (checkpoint kept/evicted, slot displaced parked/dropped, restore ok/failed, KV pool wait/short/exhausted, RAM guard), `basalt_cache_checkpoints_invalidated_total`.
- `basalt_server_events_total{event=thinking_reopened_closed}` counts the protocol guard of 0027. The server log line `after the close: <markers>` shows the first 8 tokens after a forced close as block markers and dots, never text.
- Effective reuse vs the ideal, same denominators: `sum(basalt_prefix_reused_tokens_total) / sum(basalt_prefix_ideal_tokens_total{bound="unbounded"})` and, for the achievable bound, `{bound="capacity"}`. The proposed target (within 3 pp of the achievable exact-prefix ideal, >= 2 h of real traces) reads off these two ratios; the ideal is block-granular (256 tokens), a lower bound by under one block a request. The capacity bound defaults to slots x max context (parked conversations would add to it) and can be set with `BASALT_PREFIX_CAPACITY_TOKENS`. `BASALT_PREFIX_LEDGER=0` turns the ledger off. Ids are hashed in blocks, sessions are hashed, nothing is logged or exported.
- Reasons are attributions from engine evidence in the request's window; with concurrent requests they can mix. `unattributed` means the engine reported nothing that explains the loss.

## Rollback triggers (immediate)
Cross-session contamination; cache corruption; reproducible incorrect speculative execution; uncontrolled OOM; GPU reset or persistent driver failure; repeated engine crashes; systematic invalid tool behaviour; failure to preserve user work in a switch. Procedure: `inkling2-engine-switch rollback` (or `switch qwen`), then `journalctl -u inkling2-rtx` and the metrics above are the evidence. Ordinary wrong answers are quality records, not incidents.

## Authorization points (none given yet)
1. Copy the pack to `/var/lib/vllm/models` (19.6 GB; `/var/lib/vllm` has 993 GB free).
2. Apply the host patch and `nixos-rebuild switch` (adds the inactive unit and the switch command; Qwen keeps running).
3. A GPU window: stop Qwen for the P3 screening (<= 1.5 h) and the P4 switch/rollback tests.
4. Stage-1 activation (create the combos with `seed-experimental-combos.sh`, select the route in Menagerie).
5. Publication: the repo is about 80 commits ahead of origin; OmniRoute and Menagerie work is on local branches only.

## Measuring useful work (P7, from normal use)
Per Menagerie task: the route used (`X-OmniRoute-Served-Model`), task result and test/build outcomes (Menagerie), tool-call validity and corrective iterations (Menagerie task log), input/output/reasoning tokens and usage (OmniRoute call log), `basalt_prefix_*` deltas, TTFT and e2e (Basalt histograms), GPU power and time (dcgm-exporter / nvidia-smi), concurrent agents (`basalt_requests_running`), truncation (`basalt_requests_finished_total{finished_reason="length"}`), engine and admission failures (journal, `basalt_cache_engine_events_total`). Paired Qwen runs only for selected representative tasks. The comparison is validated tasks per GPU-hour.
