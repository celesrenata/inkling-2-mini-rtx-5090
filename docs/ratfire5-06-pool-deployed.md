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
