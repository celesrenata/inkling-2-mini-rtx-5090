import json, sys
for pc in ("6", "0"):
    d = json.load(open(f"/home/celes/inkling-evidence/ws-b/2026-11-29-nvfp4f6/b2/exact-pc{pc}.json"))
    ref = d["reference"]; names = ["conv", "struct", "prose"]
    print(f"prompt-cache {pc}")
    for n, s in d["slots"].items():
        out = []
        for mode in ("alone", "together"):
            for i, toks in enumerate(s[mode]):
                r = ref[names[i % 3]]
                k = next((j for j, (a, b) in enumerate(zip(toks, r)) if a != b), None)
                out.append(f"{mode[0]}{i}:{'=' if k is None else k}")
        print(f"  {n} slots: " + " ".join(out))
