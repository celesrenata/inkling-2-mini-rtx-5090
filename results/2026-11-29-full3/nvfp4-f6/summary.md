# inkling2-quality run: kv=nvfp4 profile=full3

- seed 1234, max-context 275456, build /nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7
- engine args: (none)
- context(s): [32768, 65536, 131072, 262144], effort low
- argv: /home/celes/f3-repo/tools/inkling2-quality/inkling2-quality run --profile full3 --python /nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python --max-context 275456 --seed 1234 --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --kv nvfp4 --engine-bin /nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7/bin/basalt --basalt-root /nix/store/70ss1vdl4icxwsqcclgcla1prnp9fiqy-basalt-inkling2-kivi-tests-0.5.7 --out /home/celes/inkling-evidence/quality/full3/nvfp4-f6
- prompt hashes: 411, digest c46bad09581720d1
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 30 | 96.7% | 1 | 100.0% (29) |
| contradiction | 72 | 98.6% | 0 | 98.6% (72) |
| crossfile | 120 | 92.5% | 3 | 94.9% (117) |
| needle | 57 | 96.5% | 0 | 96.5% (57) |
| retention | 48 | 97.9% | 0 | 97.9% (48) |
| toolcall | 145 | 89.0% | 1 | 89.6% (144) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 5 items {'codeedit': 1, 'crossfile': 3, 'toolcall': 1}

finish=length rate per test (items): codeedit 1/30 (3.3%), contradiction 0/72 (0.0%), crossfile 3/120 (2.5%), needle 0/57 (0.0%), retention 0/48 (0.0%), toolcall 1/145 (0.7%)

capacity_refused: 5 items (not counted as failures)

| ctx | kld entry |
|---|---|
| 32768 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/quality/full3/nvfp4-f6/kld/ids-32768.json", "first": 29695, "n_rows": 3072, "ids_sha256": "5008d624679edda62eb7753828bdcc89eb4f8e531c0e653d37182b04e2b2fe2e", "copy_rows": 1536} |
| 65536 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/quality/full3/nvfp4-f6/kld/ids-65536.json", "first": 62463, "n_rows": 3072, "ids_sha256": "aec657e9d77b805bb06e5eab9180a18545f6b0a4172a5b19a1681a3dae993b4b", "copy_rows": 1536} |
| 131072 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/quality/full3/nvfp4-f6/kld/ids-131072.json", "first": 127999, "n_rows": 3072, "ids_sha256": "85f01b4d142b63f0664d375f7f13c666984e8b08eb377263f8c4a0a036aaa815", "copy_rows": 1536} |
| 262144 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/quality/full3/nvfp4-f6/kld/ids-262144.json", "first": 259071, "n_rows": 3072, "ids_sha256": "0b58392409a31ade38a0131cd2dd5ff3c83b3d5496be6c8f5e05168e618654fa", "copy_rows": 1536} |

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
