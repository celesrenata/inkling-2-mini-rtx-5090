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
