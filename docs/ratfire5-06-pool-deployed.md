# RATFIRE Stampede pool engine deployed to production (2026-12-01 03:51-03:52 PST, authorized by the user)

Production is system-484 (`/nix/store/qgbsilc2qz76ighg2p2l6gxx4hskdvnz-nixos-system-esnixi-26.11.20261121.2786a2a`, GC-rooted by the
profile and `/nix/var/nix/gcroots/viper-pool-system`). Before: system-483. One inkling2-rtx restart, about 17 s to loaded.

## What changed
- Engine `basalt-ratfire-pool` (dkv4 + 0048-0054 + 0057), built by the host flake: `/nix/store/yancml03zch3s9r801d0pa1d9y9534x5-basalt-inkling2-ratfire-pool-0.5.7`.
  This is not the `zsxkpa05...` path tested earlier: the host flake builds with the host's nixpkgs; same patches and sources.
- Profile `nvfp4f6-6x256k-af6-pool`, `conversationCacheMiB = 32768` (new `--conversation-cache-mib 32768 --conversation-cache-slots 16`).
  Everything else unchanged (A-f6 pack, six slots of up to 262,144, NVFP4 f6 KV, int8 drafter KV, checkpoint pool 8,192 MiB).
- `nix store diff-closures`: only `basalt-inkling2-ratfire-dkv4` replaced by `basalt-inkling2-ratfire-pool`. The unit differs by the engine
  path, the wrapper path and the two conversation-cache arguments.
- Host config (`/home/celes/sources/celesrenata/nix-flakes-refactored`, working tree, still uncommitted like the rest of its pending work):
  `flake.nix` input `inkling2` -> `ref=ratfire5&rev=2fb1233...` (this repo's `ratfire3-dspark-nvfp4` pushed to the host checkout as branch
  `ratfire5`), `flake.lock` (`nix flake update inkling2` only), `esnixi/inkling2-engine.nix` (profile and ratfire enums, new
  `conversationCacheMiB` option, default 0), `esnixi/vllm-proxy.nix`. Backups of the pre-change files: `/home/celes/viper/hostbak-20261201-034441`,
  `/root/flake.lock.pre-pool`.

## Checks
- Exact deployed binary on the private port 18177 first (production stopped for it, restored): engine up with ram-cache 32768 MiB and 16
  conversation slots, two identical temperature-0 replies (correct iterative Fibonacci).
- After the switch: `/health` loaded, `max_context 262144`; journal line `ram-cache=32768MiB conversation-cache-slots=16`, six slots; one
  chat completion answered; no warnings from the unit in the first minutes. The KV pool size readout was not captured (not
  found in the journal with the greps used): to read it, restart-free, ask the engine or check the next restart's log.
- Not measured after the switch: restored-conversation behaviour under pressure on this exact build (measured earlier on the
  pool engine from the repo build: parked-restore failures 28 -> 0, TTFT p50 12.3 -> 6.2 s).
- Side effect seen in the switch output: `switch-to-configuration` also started `libvirtd.service`, `NetworkManager-dispatcher.service`
  and `nix-optimise.service`, which were not running (the closure diff showed no change to them). libvirtd is still active;
  NetworkManager-dispatcher is inactive (it is on demand). Check libvirtd if it should not run on this host.

## Rollback
`nixos-rebuild switch --rollback`, or `/nix/var/nix/profiles/system-483-link/bin/switch-to-configuration switch` (one restart of inkling2-rtx).
The previous engine `y38klx14...-ratfire-dkv4` stays in the store through system-483.

## Not deployed
Viper patches 0058-0071 (probes, SoA reader flag, X1 reader, comparison and noise modes) are in the repo and `basalt-ratfire-viper(-tests)`
only. The pool profile does not include them: `ratfirePool` picks 0048-0054 and 0057.
OmniRoute limits (decision 2 of the P2 status: combos at 163,840 and the custom model's input/output limits) are unchanged and still need the
user's decision.

## OmniRoute limits updated (2026-12-01 03:55-04:05 PST, authorized by the user)
Production OmniRoute (`https://omniroute.celestium.life`, management key from `/run/secrets/omniroute_management_api_key`, called from esnixi).
Backup first: `/root/omniroute-backup-20261201-035543/` on esnixi (combos, provider-models, the Inkling connection's models).
- **Provider model `inkling/inkling-2-mini`**: `inputTokenLimit` 163,840 -> **262,144**, by `POST /api/providers/5db4fd17-.../sync-models` (OmniRoute
  re-reads the engine's `/v1/models` `meta.n_ctx`, now 262,144). `GET /v1/models` shows `context_length` and `max_input_tokens` 262,144.
- **Combos `experimental/inkling` and `experimental/inkling-code`**: stored `context_length` 163,840 -> **262,144**, description text "Window 262144 is
  the slot total (prompt plus reply)", by `PUT /api/combos/<id>` with the otherwise identical body. A diff against the backup shows these two
  combos changed in `context_length`, `computed_context_length`, `description` and `updatedAt` only; the other 94 are identical.
- **Not as planned in the P2 status** (input 245,760 and output 16,384): the sync sets the input limit to the engine's full window (262,144, the same
  convention the 163,840 value had: the slot total, prompt plus reply), and the API has no field for a separate input limit or an output limit
  (`POST /api/provider-models` accepts provider, modelId, name, format, endpoints, vision; limits are dropped). A client that sends a prompt
  filling the window leaves no room for the reply; the engine, not OmniRoute, then ends the reply.
- **Not raised**: `local/esnixi` and the nine `pool/tier1/*` combos (Inkling first, Qwen second) still report 163,840. Both legs
  report 262,144; the combos' own window is stored when they were saved and I could not make it recompute (a re-save of `local/esnixi`
  returns the same 163,840). They are the production routes for real traffic, so I left them rather than guess further against the live
  router; raising them needs OmniRoute's own UI or source.
- Side effect to know about: my first attempt (`POST /api/provider-models` with the limits) turned the imported `inkling-2-mini`
  entry into a manual one and ignored the limits; it was deleted again and the provider-models list matches the backup byte for byte.
  `local/esnixi` was re-saved twice (same content, new `updatedAt`).
- Rollback: `PUT /api/combos/<id>` with the bodies in the backup's `api_combos.json` (context_length 163840 and the old description) and
  `POST .../sync-models` after a restart of the engine on a 163,840 profile.

### Follow-up (2026-12-01 ~04:10): `local/esnixi` and `pool/tier1/code`
Same backup, same method (`PUT /api/combos/<id>`, body otherwise unchanged, explicit `context_length` 262,144). Only these two of the ten
Inkling-first combos have no fallback leg below 262,144 (legs: Inkling, Qwen 262,144); `diff` against the backup: `context_length`,
`computed_context_length` and `updatedAt` changed, nothing else, and the other 92 combos are identical. The other eight (`pool/tier1/tester`,
`reviewer`, `long`, `research`, `fast`, `tiny`, `any`, `frontier`) also list `ollama-local/qwen3.8:27b-iq3-code144k` (a 144k window) and mostly
`llama-cpp/ds4-glm53`; they stay at 163,840 because a 262,144 advertisement would let a fallback leg receive prompts it cannot take.
`GET /v1/models` now shows `context_length` 262,144 for both, but `max_input_tokens` still 163,840 for them (it is derived separately; the
experimental combos show 262,144 for both). Whether OmniRoute's request path enforces `max_input_tokens` was not tested.

### Fix (2026-12-01 ~04:01): the 163,840 came from a stale Qwen override
Cause, read from OmniRoute's source (`src/app/api/v1/models/catalog.ts`, `buildComboCatalogMetadata`): a combo's `max_input_tokens` is the
minimum over its legs, capped by its own `context_length`. The Qwen leg `vllm/qwen3.8-27b-nvfp4` carried model-capability overrides from
2026-10-29 pinning `context_length` and `max_input_tokens` at 163,840 (`GET /api/model-capability-overrides`). The Qwen service itself runs with
`MAX_TOKENS=262144` (its journal: `kv pool: 9233 pages (590912 tokens), max_tokens 262144`), and its synced `inputTokenLimit` is 262,144.
Change: `PATCH /api/model-capability-overrides` `{target: vllm/qwen3.8-27b-nvfp4, key: context_length|max_input_tokens, value: 262144}`. The previous
override list is saved as `api_model-capability-overrides.json` in the same backup directory.
Result (`GET /v1/models`): `local/esnixi`, `pool/tier1/code`, `experimental/inkling`, `experimental/inkling-code`, `inkling/inkling-2-mini`:
`context_length` and `max_input_tokens` 262,144. The eight pool combos with the 144k Ollama leg stay at 163,840 (unchanged decision above).
End-to-end check through the production router: `POST /v1/chat/completions` model `local/esnixi`, a 219,346-token prompt, `max_tokens` 16:
HTTP 200 in 20.5 s, served by `inkling-2-mini`, usage 219,346 + 16. Prompts above the old 163,840 limit are accepted and routed.
