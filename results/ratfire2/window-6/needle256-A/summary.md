# inkling2-quality run: kv=nvfp4 profile=full2

- seed 101, max-context 262144, build None
- engine args: (none)
- context(s): [262144], effort low
- argv: /Users/celes/sources/celesrenata/inkling-2-mini-rtx-5090/tools/ratfire2/../inkling2-quality/inkling2-quality run --endpoint http://192.168.133.3:18081 --served-model inkling-2-mini --kv nvfp4 --profile full2 --tests needle --context 256K --max-context 262144 --split development --seed 101 --out results/ratfire2/window-6/needle256-A
- prompt hashes: 3, digest 4cb103bb7ebd01db
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

capacity_refused: 3 items (not counted as failures)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
