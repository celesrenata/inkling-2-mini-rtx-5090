# inkling2-quality run: kv=nvfp4 profile=full

- seed 1234, max-context 267264, build /nix/store/3fdxm08zaa0qvxqazqsjhyrws4g6kv79-basalt-inkling2-nvfp4kv-writer-0.5.7
- engine args: (none)
- context(s): [32768, 131072, 262144], effort low
- argv: /home/celes/sources/celesrenata/inkling-2-mini-rtx-5090/tools/inkling2-quality/inkling2-quality run --kv nvfp4 --profile full --tests kld --context 32K,128K,256K --engine-bin /nix/store/3fdxm08zaa0qvxqazqsjhyrws4g6kv79-basalt-inkling2-nvfp4kv-writer-0.5.7/bin/basalt --model /home/celes/inkling-models/Inkling-2-Mini-NVFP4-MX8.basalt --basalt-root /nix/store/3fdxm08zaa0qvxqazqsjhyrws4g6kv79-basalt-inkling2-nvfp4kv-writer-0.5.7 --python /nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python --max-context 267264 --seed 1234 --out /home/celes/inkling-evidence/nvfp4-accuracy/run/tf-mse+r16
- prompt hashes: 3, digest d7607519de62964e
- token counts approximate: False
- complete: True

| test | items | mean score | finish=length | mean excl. truncated (n) |
|---|---|---|---|---|

finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): 0 items

| ctx | kld entry |
|---|---|
| 32768 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/nvfp4-accuracy/run/tf-mse+r16/kld/ids-32768.json", "first": 29695, "n_rows": 3072, "ids_sha256": "5008d624679edda62eb7753828bdcc89eb4f8e531c0e653d37182b04e2b2fe2e", "copy_rows": 1536} |
| 131072 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/nvfp4-accuracy/run/tf-mse+r16/kld/ids-131072.json", "first": 127999, "n_rows": 3072, "ids_sha256": "85f01b4d142b63f0664d375f7f13c666984e8b08eb377263f8c4a0a036aaa815", "copy_rows": 1536} |
| 262144 | {"status": "ok", "ids_path": "/home/celes/inkling-evidence/nvfp4-accuracy/run/tf-mse+r16/kld/ids-262144.json", "first": 259071, "n_rows": 3072, "ids_sha256": "0b58392409a31ade38a0131cd2dd5ff3c83b3d5496be6c8f5e05168e618654fa", "copy_rows": 1536} |

Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.
