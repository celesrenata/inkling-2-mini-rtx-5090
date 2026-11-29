# inkling2-quality run: kv=nvfp4 profile=click1

- seed 2000, max-context 144384, build /nix/store/nwhah35py2xxpm7mgrg6xd126a9fi5g6-basalt-inkling2-kivi-tests-0.5.7
- engine args: (none)
- context(s): [32768, 131072], effort low
- argv: /home/celes/iq-cur/inkling2-quality run --profile click1 --split qualification --seed 2000 --kv nvfp4 --max-context 144384 --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --engine-bin /nix/store/nwhah35py2xxpm7mgrg6xd126a9fi5g6-basalt-inkling2-kivi-tests-0.5.7/bin/basalt --basalt-root /nix/store/nwhah35py2xxpm7mgrg6xd126a9fi5g6-basalt-inkling2-kivi-tests-0.5.7 --python /nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python --out /home/celes/inkling-evidence/quality/click1L-nvfp4f6-q2000
- prompt hashes: 36, digest 4b4f2c81e4fc5ac0
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 36 | 100.0% | 0 | 100.0% (36) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

finish=length rate per test (items): codeedit 0/36 (0.0%)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
