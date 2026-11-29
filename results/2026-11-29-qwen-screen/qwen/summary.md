# inkling2-quality run: kv=endpoint profile=full3

- seed 1234, max-context 262144, build None
- engine args: (none)
- context(s): [32768, 65536, 131072, 262144], effort low
- argv: /home/celes/iq-cur/inkling2-quality run --profile full3 --seed 1234 --kv endpoint --endpoint http://127.0.0.1:8010 --served-model qwen3.8-27b-nvfp4 --tests needle,crossfile,contradiction,retention,toolcall,codeedit --effort low --max-context 262144 --label qwen-screen-full3-s1234 --out /home/celes/inkling-evidence/qwen/2026-11-29-screen-full3-s1234/run
- prompt hashes: 407, digest 12aad17c5676fc81
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 30 | 100.0% | 0 | 100.0% (30) |
| contradiction | 72 | 100.0% | 0 | 100.0% (72) |
| crossfile | 120 | 89.2% | 0 | 89.2% (120) |
| needle | 48 | 93.8% | 0 | 93.8% (48) |
| retention | 48 | 97.9% | 0 | 97.9% (48) |
| toolcall | 145 | 91.0% | 0 | 91.0% (145) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

finish=length rate per test (items): codeedit 0/30 (0.0%), contradiction 0/72 (0.0%), crossfile 0/120 (0.0%), needle 0/48 (0.0%), retention 0/48 (0.0%), toolcall 0/145 (0.0%)

capacity_refused: 8 items (not counted as failures)

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
