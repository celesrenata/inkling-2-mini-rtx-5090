# RATFIRE II, P0: preserve production (2026-11-30 ~01:45 PST)

## Verified production identity (read-only, esnixi)
Matches the brief's `production` block exactly.
- Unit `inkling2-rtx.service`, MainPID 3924429, active since 2026-11-30 01:29:14 PST, NRestarts 0, start limit 5 per 600 s.
- Engine: `--engine-bin /nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7/bin/basalt` (flake attr `basalt-ratfire-spec`). Wrapper: `inkling2-candidate` (`/nix/store/pxchzsqw...`).
- Model `/var/lib/vllm/models/Inkling-2-Mini-NVFP4-MX8.basalt`, 19,606,374,189 B (same size as `~/inkling-models/`).
- Flags `--kv nvfp4 --parallel 4 --max-context 163840 --prompt-cache 24 --checkpoint-pool-mib 8192`; env from unit: writer f6, reader d1, prompt attention fp8, quantum 4096; env from drop-in: the seven `BASALT_*` RATFIRE values.
- Drop-in `/run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf` is runtime only (lost at reboot).
- GPU: RTX 5090, 20,590 MiB used of 32,607 MiB at idle-in-service, power limit 575 W (unchanged).
- Local repo: `main` ahead of origin by 107 commits (the status report said 106; this phase adds commits). Untracked results and `.worktrees/` are left alone.

## Persistence (not deployed)
`nix/module.nix` gains `services.inkling2-rtx.ratfire.{enable,enginePackage,promptCache,checkpointPoolMiB,environment}`. Defaults reproduce the drop-in; `enable = false` leaves the unit unchanged. Parse-checked only; no `nixos-rebuild` was run. Deployment needs an authorized window and the host flake input repointed to a reviewed revision (still `/home/celes/inkling-repo-p2`). The checkpoint pool is page-locked host memory, not VRAM.

## Lifecycle tool: `tools/ratfire2/gpu-experiment.sh`
`identity`, `preflight`, `run`, `restore`. Behavior:
- Preflight runs before production is touched: executable nix-store binary, flags in `--help`, a denylist for flags the engine lists but Inkling refuses (`--draft-experts`, `--prompt-cache-every`), model readable, size and optional sha256, start-limit headroom (needs 3 of 5 starts in the window), production active and healthy.
- The experiment is a separate drop-in `zz-experiment-<id>.conf`; the production drop-in is never edited. Restoration removes it, restarts once, waits bounded, and compares the engine path with the recorded identity.
- No `pkill`. The benchmark runs as a child with `timeout` and a recorded PID. `reset-failed` is called once, only if the unit is in `failed` state, and there is no retry loop.
- Reports `setup_s`, `productive_s`, `restore_s`, `downtime_s` separately.
- Tested on the host: `identity` and `preflight` (pass case, `--draft-experts` refusal, start-limit headroom). `run` and `restore` were NOT executed; the first use needs a deliberate window. Production stayed active throughout.
- Found while testing: `--help` lists `--draft-experts`, so a help grep alone would not have caught the earlier refused-flag starts. Counting journal lines needs `^Starting ` only (`Started` double-counts).

## Inputs found for the graft (P1)
- Native pack already carries the drafter. GSQ-RCO pack: `~/inkling-models/Inkling-2-Mini-GSQ-RCO-IQ3_S.basalt` (12,834,661,410 B, matches `ultra-context.md`). ISTA GGUF and `tensor-allocation/` are in `~/inkling-models/ista/`.
- No `mtp.safetensors` exists on the host. `tools/convert/dspark_graft.py` expects it, so the drafter source must be either that file (HF download) or the `dspark.*` tensors read out of the native pack. The second avoids a download and guarantees the tensors are the ones production runs; it needs a small extension of the graft tool. Decision for P1.
- 24 cores, 125 GB RAM, 452 GB free on /home: CPU-side conversion and analysis can run without the GPU.
