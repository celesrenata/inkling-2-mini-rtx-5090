#!/usr/bin/env python3
"""Offline (CPU) error of the DSpark drafter's block products as the engine rounds them at load: BF16 -> Q8_0 (ggml's
quantize_row_q8_0) -> NVFP4 planes (nvfp4p::from_q8: global scale amax / (6 * 448), per 16 values a UE4M3 scale), with the
legacy amax / 6 rule and with f6 (amax / 4 instead when the 16 values' squared error is smaller). Prints per matrix the
relative L2 error against BF16 of Q8_0 and of each NVFP4 rule, and the bytes.
Usage: nix shell nixpkgs#python3Packages.numpy -c python3 drafter-weight-error.py PACK [--tools DIR]"""
import argparse
import json
import mmap
import sys
from pathlib import Path

import numpy as np

E2M1 = np.array([0, 0.5, 1, 1.5, 2, 3, 4, 6], dtype=np.float32)


def e4m3_table():
    v = []
    for c in range(127):
        e, m = (c >> 3) & 15, c & 7
        v.append(m / 8 * 2.0 ** -6 if e == 0 else (1 + m / 8) * 2.0 ** (e - 7))
    return np.array(v, dtype=np.float32)


E4M3 = e4m3_table()


def e4m3_round(x):
    """nearest positive E4M3 value (saturating at 448), as the device's __nv_cvt_float_to_fp8 SATFINITE."""
    idx = np.searchsorted(E4M3, x)
    idx = np.clip(idx, 1, len(E4M3) - 1)
    lo, hi = E4M3[idx - 1], E4M3[idx]
    return np.where(np.abs(x - lo) <= np.abs(hi - x), lo, hi).astype(np.float32)


def e2m1_round(x):
    a = np.abs(x)
    m = np.select([a <= 0.25, a < 0.75, a <= 1.25, a < 1.75, a <= 2.5, a < 3.5, a <= 5.0], [0, 1, 2, 3, 4, 5, 6], 7)
    return np.sign(x) * E2M1[m]


def q8_0(w):
    g = w.reshape(-1, 32)
    d = (np.abs(g).max(axis=1) / 127.0).astype(np.float16).astype(np.float32)
    inv = np.where(d > 0, 1.0 / np.where(d > 0, d, 1), 0)
    q = np.rint(g * inv[:, None]).clip(-127, 127)
    return (q * d[:, None]).reshape(w.shape).astype(np.float32)


def nvfp4(w, rule):
    gs = np.float32(np.abs(w).max() / (6.0 * 448.0))
    g = w.reshape(-1, 16)
    m = np.abs(g).max(axis=1)

    def at(scale_mult):
        sd = e4m3_round((m / (scale_mult * gs)).astype(np.float32))
        s = (sd * gs)[:, None]
        r = e2m1_round(np.where(s > 0, g / np.where(s > 0, s, 1), 0)) * s
        return r, ((g - r) ** 2).sum(axis=1)

    r6, e6 = at(6.0)
    if rule == "legacy":
        return r6.reshape(w.shape)
    r4, e4 = at(4.0)
    pick4 = (e4 < e6) & (m > 0)
    return np.where(pick4[:, None], r4, r6).reshape(w.shape), float(pick4.mean())


def rel(a, b):
    return float(np.linalg.norm(a - b) / np.linalg.norm(b))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("--tools", default="/nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7/tools")
    a = ap.parse_args()
    sys.path.insert(0, a.tools)
    sys.path.insert(0, str(Path(a.tools) / "convert"))
    from model_file import ModelFile
    m = ModelFile(a.pack)
    meta = json.loads(m.read("meta"))
    base = {n: m.section(n)[0] for n in m.names()}
    with open(a.pack, "rb") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        tot = {"q8": [0, 0], "legacy": [0, 0], "f6": [0, 0]}
        nbytes = 0
        print("| tensor | shape | Q8_0 rel L2 | NVFP4 legacy rel L2 | NVFP4 f6 rel L2 | f6 groups at amax/4 |")
        print("|---|---|---|---|---|---|")
        for name, e in sorted(meta["tensors"].items()):
            if not name.startswith("dspark.blk.") or not any(k in name for k in ("attn_q.", "attn_k.", "attn_v.", "attn_output.", "ffn_gate.", "ffn_up.", "ffn_down.")):
                continue
            if e["type"] not in (30, "BF16"):
                print(f"skip {name}: type {e['type']}")
                continue
            off = base[e.get("section", "gguf")] + e["offset"]
            raw = np.frombuffer(mm[off:off + e["bytes"]], dtype=np.uint16)
            w = (raw.astype(np.uint32) << 16).view(np.float32).reshape(e["shape"][::-1]).astype(np.float32)
            nbytes += w.size
            wq = q8_0(w)
            wl = nvfp4(wq, "legacy")
            wf, p4 = nvfp4(wq, "f6")
            n2 = float((w.astype(np.float64) ** 2).sum())
            for k, x in (("q8", wq), ("legacy", wl), ("f6", wf)):
                tot[k][0] += float(((x - w).astype(np.float64) ** 2).sum())
                tot[k][1] += n2
            print(f"| {name} | {list(w.shape)} | {rel(wq, w):.4f} | {rel(wl, w):.4f} | {rel(wf, w):.4f} | {100 * p4:.1f}% |")
        print(f"| all block products | {nbytes / 1e6:.1f}M values | {(tot['q8'][0] / tot['q8'][1]) ** .5:.4f} | "
              f"{(tot['legacy'][0] / tot['legacy'][1]) ** .5:.4f} | {(tot['f6'][0] / tot['f6'][1]) ** .5:.4f} | |")
        print(f"NVFP4 planes: {nbytes * 36 / 64 / 2 ** 20:.1f} MiB; Q8_0: {nbytes * 34 / 32 / 2 ** 20:.1f} MiB; BF16 {nbytes * 2 / 2 ** 20:.1f} MiB")


main()
