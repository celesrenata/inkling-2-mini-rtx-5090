# Consuming this flake from nix-flakes-refactored

> **Historical integration note.** The host now consumes this repository and runs `inkling2-rtx.service` declaratively. This document describes the original hand-applied integration patch and its assumptions; it is not a request to repeat the deployment. Verify the current host revision before applying any change.

`docs/nix-flakes-refactored-integration.patch` is the original patch. Nothing was applied to `~/sources/celesrenata/nix-flakes-refactored` when this note was written: that working tree had staged, uncommitted edits (including `esnixi/qwen3-engine.nix` and `esnixi/vllm-proxy.nix`) and was only read.
## What it does
- `flake.nix`: adds the input `inkling2.url = "github:celesrenata/inkling-2-mini-rtx-5090"` with `nixpkgs` following the host's.
- `esnixi/inkling2-engine.nix` (new): wrapper `my.engines.inkling2Native` with options `enable` (default false), `port` (default 0) and `modelFile` (default empty). It imports `inputs.inkling2.nixosModules.default`, asserts that `my.engines.qwen3Native` is off (both want the 5090), and sets `services.inkling2-rtx` with host `127.0.0.1`, user and group `vllm`, lock `/run/arcane-gpu/5090.lock` and `gpuLaunch = ./gpu_launch.py`, the same launcher `qwen3-engine.nix` uses.
## What you still do
1. Apply it: `git apply docs/nix-flakes-refactored-integration.patch` in the flake repo. It was checked with `git apply --check` against a clone of HEAD `8756993a66b265c5563864b18cb22eab3e7b931a` in host `/tmp`, and applies to HEAD only. With your staged edits in the tree, expect to apply it after you commit them.
2. Add `./inkling2-engine.nix` to the `imports` list of a module that already loads (`esnixi/vllm-proxy.nix` imports `qwen3-engine.nix` the same way). The patch does not touch `vllm-proxy.nix`, to avoid your staged changes.
3. `nix flake lock --update-input inkling2`.
4. Pick the port (no port is chosen) and the pack path before setting `my.engines.inkling2Native.enable = true`. The unit has `wantedBy = []`, so even when enabled it starts only on `systemctl start inkling2-rtx`, and then it needs `arcane-gpu-lock.service` and the 5090 lock, which `qwen27b` holds while it serves.
## Not done
Nothing here was evaluated inside the host's real configuration, and no `nixos-rebuild` was run. The module's own evaluation checks run in this repo (`checks.x86_64-linux.module-eval`).
