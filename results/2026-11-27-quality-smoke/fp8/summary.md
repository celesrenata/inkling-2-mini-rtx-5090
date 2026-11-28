# inkling2-quality run: kv=fp8 profile=smoke

- seed 1234, max-context 267264, build /nix/store/8ni0r4a7zsyyajknm7bs654nifwaa84j-basalt-inkling2-0.5.7
- engine args: (none)
- context(s): [32768], effort low
- argv: tools/inkling2-quality/inkling2-quality run --profile smoke --kv fp8 --engine-bin /nix/store/8ni0r4a7zsyyajknm7bs654nifwaa84j-basalt-inkling2-0.5.7/bin/basalt --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --basalt-root /nix/store/8ni0r4a7zsyyajknm7bs654nifwaa84j-basalt-inkling2-0.5.7 --python /nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python --max-context 267264 --seed 1234 --out /home/celes/inkling-evidence/quality/smoke/fp8
- prompt hashes: 37, digest babff28f3b4820c7
- token counts approximate: False
- complete: True

| test | items | mean score |
|---|---|---|
| codeedit | 6 | 100.0% |
| contradiction | 8 | 100.0% |
| crossfile | 10 | 90.0% |
| needle | 32 | 96.9% |
| toolcall | 8 | 100.0% |

| ctx | kld entry |
|---|---|
| 32768 | {"status": "capacity_refused", "ids_path": "/home/celes/inkling-evidence/quality/smoke/fp8/kld/ids-32768.json", "first": 31743, "ids_sha256": "5008d624679edda62eb7753828bdcc89eb4f8e531c0e653d37182b04e2b2fe2e", "copy_rows": 0} |

SMOKE: no verdict

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
