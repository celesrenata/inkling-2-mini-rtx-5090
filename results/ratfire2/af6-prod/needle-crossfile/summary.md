# inkling2-quality run: kv=nvfp4 profile=full2

- seed 101, max-context 144384, build None
- engine args: (none)
- context(s): [32768, 131072], effort low
- argv: tools/inkling2-quality/inkling2-quality run --endpoint http://192.168.133.3:18081 --served-model inkling-2-mini --kv nvfp4 --profile full2 --tests needle,crossfile --context 32K,128K --split development --seed 101 --out results/ratfire2/af6-prod/needle-crossfile
- prompt hashes: 90, digest fa218449dffa0c51
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| crossfile | 80 | 98.8% | 0 | 98.8% (80) |
| needle | 30 | 90.0% | 0 | 90.0% (30) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

finish=length rate per test (items): crossfile 0/80 (0.0%), needle 0/30 (0.0%)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
