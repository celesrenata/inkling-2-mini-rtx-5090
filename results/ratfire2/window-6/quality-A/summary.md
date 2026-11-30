# inkling2-quality run: kv=nvfp4 profile=full2

- seed 101, max-context 144384, build None
- engine args: (none)
- context(s): [32768, 131072], effort low
- argv: /Users/celes/sources/celesrenata/inkling-2-mini-rtx-5090/tools/ratfire2/../inkling2-quality/inkling2-quality run --endpoint http://192.168.133.3:18081 --served-model inkling-2-mini --kv nvfp4 --profile full2 --tests needle,crossfile,toolcall,codeedit --context 32K,128K --split development --seed 101 --out results/ratfire2/window-6/quality-A
- prompt hashes: 180, digest 527b86c0eab5d7ce
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 30 | 100.0% | 0 | 100.0% (30) |
| crossfile | 80 | 97.5% | 0 | 97.5% (80) |
| needle | 30 | 93.3% | 0 | 93.3% (30) |
| toolcall | 60 | 78.3% | 0 | 78.3% (60) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

finish=length rate per test (items): codeedit 0/30 (0.0%), crossfile 0/80 (0.0%), needle 0/30 (0.0%), toolcall 0/60 (0.0%)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
