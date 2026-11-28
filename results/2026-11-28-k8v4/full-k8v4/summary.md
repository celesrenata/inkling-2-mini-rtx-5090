# inkling2-quality run: kv=k8v4 profile=full

- seed 1234, max-context 267264, build /nix/store/wrbv56k340qhyyw9vbp5vkr7i19cj2c6-basalt-inkling2-k8v4-0.5.7
- engine args: (none)
- context(s): [32768, 65536, 131072, 262144], effort low
- argv: /home/celes/sources/celesrenata/inkling-2-mini-rtx-5090/tools/inkling2-quality/inkling2-quality run --profile full --kv k8v4 --engine-bin /nix/store/wrbv56k340qhyyw9vbp5vkr7i19cj2c6-basalt-inkling2-k8v4-0.5.7/bin/basalt --basalt-root /nix/store/wrbv56k340qhyyw9vbp5vkr7i19cj2c6-basalt-inkling2-k8v4-0.5.7 --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --python /nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python --max-context 267264 --seed 1234 --out /home/celes/inkling-evidence/k8v4/full-k8v4
- prompt hashes: 315, digest 8f97be336f0f1de8
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|
| codeedit | 24 | 100.0% | 0 | 100.0% (24) |
| contradiction | 72 | 98.6% | 0 | 98.6% (72) |
| crossfile | 120 | 95.8% | 1 | 96.6% (119) |
| needle | 128 | 87.5% | 16 | 100.0% (112) |
| retention | 48 | 97.9% | 0 | 97.9% (48) |
| toolcall | 60 | 100.0% | 0 | 100.0% (60) |

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 17 items {'crossfile': 1, 'needle': 16}

capacity_refused: 3 items (not counted as failures)

| ctx | kld entry |
|---|---|
| 32768 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/k8v4/full-k8v4/kld/ids-32768.json", "first": 29695, "n_rows": 3072, "ids_sha256": "5008d624679edda62eb7753828bdcc89eb4f8e531c0e653d37182b04e2b2fe2e", "copy_rows": 1536} |
| 65536 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/k8v4/full-k8v4/kld/ids-65536.json", "first": 62463, "n_rows": 3072, "ids_sha256": "aec657e9d77b805bb06e5eab9180a18545f6b0a4172a5b19a1681a3dae993b4b", "copy_rows": 1536} |
| 131072 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/k8v4/full-k8v4/kld/ids-131072.json", "first": 127999, "n_rows": 3072, "ids_sha256": "85f01b4d142b63f0664d375f7f13c666984e8b08eb377263f8c4a0a036aaa815", "copy_rows": 1536} |
| 262144 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/k8v4/full-k8v4/kld/ids-262144.json", "first": 259071, "n_rows": 3072, "ids_sha256": "0b58392409a31ade38a0131cd2dd5ff3c83b3d5496be6c8f5e05168e618654fa", "copy_rows": 1536} |

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
