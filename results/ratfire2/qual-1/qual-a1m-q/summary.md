# inkling2-quality run: kv=nvfp4 profile=full3

- seed 2000, max-context 144384, build None
- engine args: (none)
- context(s): [32768, 131072], effort low
- argv: /Users/celes/sources/celesrenata/inkling-2-mini-rtx-5090/tools/ratfire2/../inkling2-quality/inkling2-quality run --endpoint http://192.168.133.3:18081 --served-model inkling-2-mini --kv nvfp4 --profile full3 --tests toolcall,codeedit --context 32K,128K --split qualification --seed 2000 --out results/ratfire2/qual-1/qual-a1m-q
- prompt hashes: 175, digest 97786721049c6224
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 30 | 90.0% | 0 | 90.0% (30) |
| toolcall | 145 | 87.6% | 0 | 87.6% (145) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

finish=length rate per test (items): codeedit 0/30 (0.0%), toolcall 0/145 (0.0%)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
