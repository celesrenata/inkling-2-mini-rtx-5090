#!/usr/bin/env python3
"""Layer-level precision allocation from the per-layer KLD sweep (results/ratfire2/sens-1/summary.txt).

Options per layer: native (NVFP4 L0-19, MXFP8 L20-23), iq (the ISTA blob), nvfp4 (L20-23 only, requantized from MXFP8).
Cost model, ADDITIVE (checked: sum of per-layer IQ deltas 0.0347 vs the full-pack delta 0.0340; the 20-chunk deltas have a noise of
about +-0.0003): KLD = base + sum of per-layer deltas. NVFP4-from-MXFP8 per-layer delta is NOT measured per layer; the measured
total for all four (A-mse, +0.00158) is split equally, an assumption. Exact DP over MiB saved.
Output is a prediction to be confirmed by building and measuring the chosen packs.
"""
import re, sys, json
KLD = {}
for l in open(sys.argv[1] if len(sys.argv) > 1 else "results/ratfire2/sens-1/summary.txt"):
    m = re.match(r"(\w+) rc=0 KLD mean ([\d.]+)", l)
    if m: KLD[m[1]] = float(m[2])
base = KLD["N"]
NAT = [546.8] * 20 + [1002.4] * 4
IQ = [217.7,217.7,308.8,258.2,349.3,349.3,389.8,349.3,430.3,460.7,460.7,430.3,369.6,430.3,369.6,460.7,389.8,430.3,349.3,349.3,430.3,460.7,430.3,389.8]
NV = 546.8
A_TOTAL = 0.00817 - 0.00659
VIS = [1]*6 + [3]*13 + [1]*5
opts = []   # per layer: list of (name, resident MiB, delta, visit-weighted MiB)
for L in range(24):
    o = [("native", NAT[L], 0.0, VIS[L]*NAT[L]), ("iq", IQ[L], KLD[f"L{L}"] - base, VIS[L]*IQ[L])]
    if L >= 20: o.append(("nvfp4", NV, A_TOTAL / 4, VIS[L]*NV))
    opts.append(o)
# DP: state = MiB saved (rounded) -> (min delta, choice list)
best = {0: (0.0, [])}
for L in range(24):
    new = {}
    for s, (d, ch) in best.items():
        for name, mib, dl, _ in opts[L]:
            s2 = s + round(NAT[L] - mib); d2 = d + dl
            if s2 not in new or d2 < new[s2][0]: new[s2] = (d2, ch + [name])
    best = new
front = []
cur = 1e9
for s in sorted(best, reverse=True):
    d, ch = best[s]
    if d < cur: front.append((s, d, ch)); cur = d
front.sort()
def row(s, d, ch):
    vw = sum(o[3] for L, c in enumerate(ch) for o in opts[L] if o[0] == c)
    return f"| {s/1024:.2f} | {s/1024*74898/1000:.0f}k | {base+d:.5f} | {vw/1024:.1f} | " + ",".join(f"{L}:{c[0]}" for L, c in enumerate(ch) if c != "native") + " |"
print("| saved GiB | extra KV positions | predicted KLD (20-chunk scale, native 0.00602) | visit-weighted GiB (native 28.5) | non-native layers (i=IQ, n=NVFP4) |\n|---|---|---|---|---|")
want = [0.5, 1.0, 1.78, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.73]
shown = set()
for w in want:
    c = [f for f in front if f[0] / 1024 >= w]
    if c and c[0][0] not in shown: shown.add(c[0][0]); print(row(*c[0]))
