# inkling2-quality run: kv=nvfp4 profile=full3

- seed 2001, max-context 144384, build None
- engine args: (none)
- context(s): [32768, 131072], effort low
- argv: /Users/celes/sources/celesrenata/inkling-2-mini-rtx-5090/tools/ratfire2/../inkling2-quality/inkling2-quality run --endpoint http://192.168.133.3:18081 --served-model inkling-2-mini --kv nvfp4 --profile full3 --tests codeedit --context 32K,128K --split qualification --seed 2001 --out results/ratfire2/af6-seeds/codeedit-af6-s-s2001
- prompt hashes: 30, digest ccc1c283309ead97
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 30 | 100.0% | 0 | 100.0% (30) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

finish=length rate per test (items): codeedit 0/30 (0.0%)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
