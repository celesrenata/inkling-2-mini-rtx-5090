# inkling2-quality run: kv=kivi5i4 profile=full3

- seed 1234, max-context 275456, build /nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7
- engine args: (none)
- context(s): [32768, 65536, 131072, 262144], effort low
- argv: /home/celes/f3-repo/tools/inkling2-quality/inkling2-quality run --profile full3 --tests crossfile,toolcall,codeedit --python /nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python --max-context 275456 --seed 1234 --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --kv kivi5i4 --engine-bin /nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7/bin/basalt --basalt-root /nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7 --budget-seconds 4500 --out /home/celes/inkling-evidence/quality/full3/kivi5i4
- prompt hashes: 300, digest 2bc2e475c58306ff
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 30 | 96.7% | 0 | 96.7% (30) |
| crossfile | 120 | 94.2% | 2 | 95.8% (118) |
| toolcall | 145 | 90.3% | 1 | 91.0% (144) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 3 items {'crossfile': 2, 'toolcall': 1}

finish=length rate per test (items): codeedit 0/30 (0.0%), crossfile 2/120 (1.7%), toolcall 1/145 (0.7%)

capacity_refused: 5 items (not counted as failures)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
