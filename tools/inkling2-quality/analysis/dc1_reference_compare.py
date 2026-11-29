import json, glob
O = "/home/celes/inkling-evidence/ws-b/2026-11-29-nvfp4f6/b2"
runs = {"nvfp4-f6 pc0": "exact-pc0", "nvfp4-f6 pc6": "exact-pc6", "nvfp4-shipped pc6": "exact-pc6-nvfp4-shipped",
        "nvfp4-legacy-reader pc6": "exact-pc6-nvfp4-rlegacy", "fp8 pc6": "exact-pc6-fp8", "fp16 pc6": "exact-pc6-fp16"}
R = {k: json.load(open(f"{O}/{v}.json"))["reference"] for k, v in runs.items()}
base = R["nvfp4-f6 pc0"]
def first_diff(a, b):
    return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), None)
for k in runs:
    print(f"{k:26s}", {n: first_diff(R[k][n], base[n]) for n in ("conv", "struct", "prose")})
