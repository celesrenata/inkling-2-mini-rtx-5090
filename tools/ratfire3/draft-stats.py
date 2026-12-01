#!/usr/bin/env python3
"""Drafter statistics from --draft-log files (patch 0039): solo windows (FILE, 'W' lines) and batch windows (FILE.batch,
'B' lines). A window of T rows offers T - 1 drafts and commits a + 1 tokens (a drafts kept, then the target's own token).
Lookup windows (suffix proposals, not the drafter's) count in the commit totals and are left out of the drafter's
acceptance. Usage: draft-stats.py <tag>=<file.draft> ...   (FILE.batch is read when present)"""
import os
import sys


def windows(path):
    for p, kind in ((path, "W"), (path + ".batch", "B")):
        if not os.path.exists(p):
            continue
        with open(p) as f:
            for line in f:
                x = line.split()
                if not x or x[0] != kind:
                    continue
                if kind == "W":
                    T, a, sfx = int(x[1]), int(x[2]), int(x[3])
                    yield "solo", T, a, sfx, float(x[5])
                else:
                    T, a, sfx = int(x[3]), int(x[4]), int(x[5])
                    yield "batch", T, a, sfx, None


def stats(tag, path):
    out = {}
    for kind, T, a, sfx, verify_ms in windows(path):
        s = out.setdefault(kind, {"n": 0, "commit": 0, "rows": 0, "lookup": 0, "offered": [0] * 16, "kept": [0] * 16, "reached": [0] * 16, "verify": [], "dw": 0})
        s["n"] += 1
        s["commit"] += a + 1
        s["rows"] += T
        if verify_ms is not None:
            s["verify"].append(verify_ms)
        if sfx:
            s["lookup"] += 1
            continue
        if T > 1:
            s["dw"] += 1
        for i in range(1, T):
            s["offered"][i] += 1
            if a >= i - 1:
                s["reached"][i] += 1
            if a >= i:
                s["kept"][i] += 1
    for kind, s in sorted(out.items()):
        if s["n"] == 0:
            continue
        off = sum(s["offered"])
        kept = sum(s["kept"])
        pos = " ".join(f"{s['kept'][i] / s['offered'][i]:.2f}" if s["offered"][i] else "-" for i in range(1, 8))
        cond = " ".join(f"{s['kept'][i] / s['reached'][i]:.2f}" if s["reached"][i] else "-" for i in range(1, 8))
        v = sorted(s["verify"])
        vm = f", verify ms median {v[len(v) // 2]:.2f}" if v else ""
        print(f"{tag:6s} {kind:5s} windows {s['n']:6d}  committed/window {s['commit'] / s['n']:.3f}  rows/window {s['rows'] / s['n']:.2f}  "
              f"committed/row {s['commit'] / s['rows']:.3f}  lookup {100 * s['lookup'] / s['n']:.1f}%  kept/offered {kept / max(off, 1):.3f}  "
              f"kept|offered by position 1..7: {pos}  kept|previous kept: {cond}{vm}")


for arg in sys.argv[1:]:
    tag, path = arg.split("=", 1)
    stats(tag, path)
