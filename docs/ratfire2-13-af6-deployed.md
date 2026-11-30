# RATFIRE II: A-f6 deployed to production (2026-11-30 12:28 PST, authorized by the user)

## What changed
Runtime drop-in `/run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf` rewritten by `tools/ratfire2/deploy-af6.sh apply`:
- `--model /var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt` (sha256 `1edb0b9a2a0b5b0f36cffe37c09f62ade793aeee90b5a6366aa3d0f1d9f050e9`, checked before the switch)
- `--engine-bin /nix/store/5bk2sk44gzf73xyp6189bq5biq36a2ir-basalt-inkling2-ratfire-dkv-0.5.7/bin/basalt` (production engine + patch 0042; GC root `/nix/var/nix/gcroots/ratfire2-dkv`)
- `--max-context 245760`, `Environment=BASALT_DSPARK_KV=int8`; every other flag and RATFIRE environment value unchanged.
Engine readout after the switch: `KV pool: 11605 MiB, 983040 positions across the 4 slots (245760 a slot when all are full)`; `/health` `max_context 245760`, `loaded true`. Smoke request answered correctly. Downtime: one restart (about 15 s to loaded).

## Rollback
`bash /root/deploy-af6.sh rollback /var/lib/inkling2-rtx/ratfire2/prod-backup-20261130-122819` restores the previous drop-in (native pack, `basalt-ratfire-spec`, 4 x 163,840) and restarts. The previous engine is protected by GC root `/nix/var/nix/gcroots/ratfire-spec-rollback`.

## Not persistent
Like the RATFIRE drop-in before it, this lives in /run: a reboot returns to the frozen unit (`inkling2-candidate`, native, no RATFIRE settings). The declarative equivalent is the module profile `nvfp4f6-4x240k-af6` with `ratfire.enginePackage = basalt-ratfire-dkv` and the A-f6 `modelPath` (docs/ratfire2-recommendation.md section 4); applying it needs a host rebuild with the flake input repointed.

## Checks run against the deployed service (no extra restarts)
- **Four slots near full:** `4x240Ki homog:coding --fill 0.93`: four concurrent prompts of 228,312-228,489 tokens (about 913k positions live at once), 4/4 ok, no errors in the journal; concurrent prefill 81.3 s, replies 289-512 tokens. Raw: `results/ratfire2/af6-prod/load-4x240/`.
- **Needle and crossfile** (development seed 101, 32K/128K, same prompts as the native reference in `quality-3/N`): crossfile 98.8% vs native 98.8% (1/1 discordant, pass). Needle 90.0% vs native 93.3%: 2 worse / 1 better of 30 (one 32K item lost, one 128K item gained, plus one more), exact p_loss 0.50; the harness G2 bound for needle fails at this n (lower -13.3 < -10). A-mse scored needle 93.3% on the same prompts. Small-sample result; watch, not a rollback trigger on its own. Raw: `results/ratfire2/af6-prod/needle-crossfile/`, gates `compare-nc/`.

## Persistent configuration (prepared and built, NOT switched; 2026-11-30 ~12:50)
Host config repo `/home/celes/sources/celesrenata/nix-flakes-refactored` (working tree, uncommitted; it already held other uncommitted work, and before these edits it evaluated to exactly the running system `6nv8p8gs...`, so the edits below are the only change):
- `flake.nix`: `inkling2.url = "git+file:///home/celes/sources/celesrenata/inkling-2-mini-rtx-5090?ref=ratfire2&rev=db25d00d..."` (this repository's local main, pushed to the host checkout as branch `ratfire2`; replaces `/home/celes/inkling-repo-p2`). Not a public revision.
- `flake.lock`: only `inkling2` and its `basalt` input changed (`nix flake update inkling2`).
- `esnixi/inkling2-engine.nix`: profile enum gains `nvfp4f6-4x200k-dkv` and `nvfp4f6-4x240k-af6`; new option `ratfire = off|spec|dkv` mapped to the flake module's `ratfire.{enable,enginePackage}`.
- `esnixi/vllm-proxy.nix`: `profile = "nvfp4f6-4x240k-af6"; ratfire = "dkv"; modelFile = /var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt`.
Backups of the three edited files: `/root/rf2-hostbak-*`, lock `/tmp/rf2-flake.lock.bak`.
Built system: `/nix/store/26cz7792jvds5r4fdjwnicdhj93fs60r-nixos-system-esnixi-26.11.20261121.2786a2a` (GC root `/nix/var/nix/gcroots/ratfire2-system`). `nix store diff-closures` against the running system: only `basalt-inkling2-ratfire-dkv` added, and it is the same store path (`5bk2sk44...`) that was tested and is serving now. The generated unit's ExecStart and environment equal the running runtime drop-in (model, engine, `--max-context 245760`, `--prompt-cache 24 --checkpoint-pool-mib 8192`, all RATFIRE values, `BASALT_DSPARK_KV=int8`); the rest of the unit is identical.

Apply (one restart of inkling2-rtx, nothing else changes):
```
rm /run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf     # let the declarative unit govern
nix-env -p /nix/var/nix/profiles/system --set /nix/store/26cz7792jvds5r4fdjwnicdhj93fs60r-nixos-system-esnixi-26.11.20261121.2786a2a   # new system generation
/nix/store/26cz7792jvds5r4fdjwnicdhj93fs60r-nixos-system-esnixi-26.11.20261121.2786a2a/bin/switch-to-configuration switch   # activates and installs the boot entry
```
(equivalently `nixos-rebuild switch --flake path:/home/celes/sources/celesrenata/nix-flakes-refactored#esnixi`, which rebuilds the same path). Rollback: `nixos-rebuild switch --rollback`, or restore the backed-up files and rebuild.

## Update 2026-11-30 ~13:07: six slots, persistent
- The 4 x 245,760 generation (`26cz7792...`, system-481) had been switched in at 12:51 and the runtime drop-in removed (production was declarative from then on).
- This repository at `cdee1ae` adds profile `nvfp4f6-6x256k-af6` (module eval check passes); pushed to the host checkout's `ratfire2` branch. Host config: flake input rev `cdee1ae`, profile enum extended, `vllm-proxy.nix` profile `nvfp4f6-6x256k-af6`; `nix flake update inkling2` only.
- New generation `/nix/store/l9j1isli89zr9mrjmlwl8i8rwryfrwzy-nixos-system-esnixi-26.11.20261121.2786a2a` (system-482): store-path closure identical by name to system-481; the inkling2-rtx unit differs only in `--parallel 6 --max-context 262144`. Switched with `switch-to-configuration switch` (one inkling2-rtx restart). The activation also started `libvirtd.service` (socket/dispatcher reactivation, unrelated to this change). `open-webui.service` was already in failed state before the switch and still is.
- Verified: unit active, `/health` `max_context 262144`, engine `KV pool: 11354 MiB, 958416 positions across the 6 slots (159736 a slot when all are full; one slot can reach 262144)`, `slots 6 x up to 262144`, a chat request answered.
- Rollback: `nixos-rebuild switch --rollback` (to system-481, 4 x 245,760), or set the profile back in `esnixi/vllm-proxy.nix`.
- Host config repo edits remain uncommitted in its working tree (it holds other unrelated uncommitted work).
