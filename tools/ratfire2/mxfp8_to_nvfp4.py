#!/usr/bin/env python3
"""Requantize native MXFP8 expert layers (type 46) of the official pack to NVFP4 (type 40) on the CPU.

  mxfp8_to_nvfp4.py --native N.basalt --layer 20 --out layer-20.nvfp4.blob --stats layer-20.json
        [--rule amax6|mse] [--experts 0-127]

Source: the pack's MXFP8 blobs, which hold the official checkpoint's E4M3 codes and UE8M0 scales as stored. Nothing is
taken from a previously requantized (IQ) tensor.
Target format (checkpoint.nvfp4_rows): value = E2M1(code) * E4M3(block scale, 16 values) * s, with s = amax / 2688 per
expert and matrix group (gate and up share s_gu, down has s_d); blob = gate | up | down | FP32 {s_gu, s_gu, s_d, 0}.
The result is a NEW numerical candidate (lossy, 4-bit): per-tensor relative L2 and cosine against the MXFP8 source are
written to --stats. The output file holds the 128 experts' blobs back to back, for `pack_hybrid.py --blob-file`.
Rules: f6 = best of {amax/6, amax/4} scale codes by block squared error (Four Over Six, as the f6 KV writer); amax6 = scale code e4m3(block_amax / 6 / s) (the checkpoint convention); mse = best of {c0-1, c0, c0+1, c4}
by block squared error (c4 from amax/4), as in docs/nvfp4-accuracy.md.
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np

TOOLS = "/nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7/tools"
H, FF = 2304, 1152
E2M1 = np.array([0, .5, 1, 1.5, 2, 3, 4, 6], np.float32)


def e4m3_table() -> np.ndarray:
    t = np.zeros(256, np.float32)
    for b in range(256):
        e, m, s = (b >> 3) & 15, b & 7, -1.0 if b & 128 else 1.0
        if e == 15 and m == 7:
            t[b] = np.nan
        elif e == 0:
            t[b] = s * m * 2.0 ** -9
        else:
            t[b] = s * (1 + m / 8) * 2.0 ** (e - 7)
    return t


E4 = e4m3_table()
E4_POS = np.where(np.isnan(E4[:127]), np.inf, E4[:127])           # codes 0..126, ascending
E4_ORDER = np.argsort(E4_POS)


def decode_mxfp8_rows(raw: np.ndarray, cols: int) -> np.ndarray:
    nb = cols // 128
    r = raw.reshape(-1, nb, 132)
    sc = np.exp2(r[..., :4].astype(np.float32) - 127.0)                      # [rows, nb, 4]
    v = E4[r[..., 4:]].reshape(-1, nb, 4, 32) * sc[..., None]
    return v.reshape(-1, cols)


def e4m3_nearest(x: np.ndarray) -> np.ndarray:
    """Nearest non-negative E4M3 code (ties to the larger neighbour), saturating at 448."""
    x = np.clip(x, 0, 448.0)
    vals = E4_POS[:126]
    i = np.searchsorted(vals, x)
    i = np.clip(i, 1, len(vals) - 1)
    lo, hi = vals[i - 1], vals[i]
    return np.where(x - lo < hi - x, i - 1, i).astype(np.uint8)


def e2m1_encode(x: np.ndarray) -> np.ndarray:
    a = np.abs(x)
    mid = (E2M1[1:] + E2M1[:-1]) / 2
    c = np.searchsorted(mid, a, side="left").astype(np.uint8)                # ties go to the lower code
    return c | ((x < 0).astype(np.uint8) << 3)


def quantize_group(w: np.ndarray, s: np.float32, rule: str):
    """w [rows, cols] float32 -> (codes [rows, cols/2] bytes per checkpoint packing, scale codes [rows, cols/16], dequantized)."""
    rows, cols = w.shape
    b = w.reshape(rows, cols // 16, 16)
    amax = np.abs(b).max(axis=2)
    c0 = e4m3_nearest(amax / 6.0 / s)
    cands = [c0]
    if rule == "mse":
        cands += [np.maximum(c0, 1) - 1, np.minimum(c0, 125) + 1, e4m3_nearest(amax / 4.0 / s)]
    elif rule == "f6":   # Four Over Six (arXiv 2512.02010), as the f6 KV writer: best of {amax/6, amax/4} per block
        cands += [e4m3_nearest(amax / 4.0 / s)]
    best_err = best_code = best_deq = None
    for c in cands:
        sc = E4[c] * s
        inv = np.where(sc > 0, 1.0 / np.where(sc > 0, sc, 1), 0).astype(np.float32)
        q = e2m1_encode(b * inv[..., None])
        deq = np.sign(b * inv[..., None]) * E2M1[q & 7] * sc[..., None]
        err = ((deq - b) ** 2).sum(axis=2)
        if best_err is None:
            best_err, best_code, best_q, best_deq = err, c, q, deq
        else:
            better = err < best_err
            best_err = np.where(better, err, best_err)
            best_code = np.where(better, c, best_code)
            best_q = np.where(better[..., None], q, best_q)
            best_deq = np.where(better[..., None], deq, best_deq)
    q = best_q.reshape(rows, cols)
    packed = (q[:, 0::2] | (q[:, 1::2] << 4)).astype(np.uint8)
    return packed, best_code.astype(np.uint8), best_deq.reshape(rows, cols)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--native", required=True); ap.add_argument("--layer", type=int, required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--stats", required=True)
    ap.add_argument("--rule", choices=["amax6", "mse", "f6"], default="amax6")
    ap.add_argument("--experts", default="0-127")
    a = ap.parse_args()
    sys.path.insert(0, TOOLS); sys.path.insert(0, TOOLS + "/convert")
    from model_file import ModelFile  # noqa: E402
    import checkpoint as C  # noqa: E402
    M = ModelFile(a.native)
    lay = {}
    for line in M.read("experts.layout").decode().splitlines():
        if line and line[0] != "#":
            v = list(map(int, line.split())); lay[v[0]] = v[1:]
    gu, d, off, blob = lay[a.layer]
    if gu != 46:
        raise SystemExit(f"layer {a.layer} is type {gu}, not MXFP8 (46)")
    rb, rbd = H // 128 * 132, FF // 128 * 132
    assert blob == 2 * FF * rb + H * rbd
    e0, _, e1 = a.experts.partition("-"); lo, hi = int(e0), int(e1 or e0)
    base = M.section("experts")[0] + off
    mm = np.memmap(a.native, dtype=np.uint8, mode="r")
    stats = {"layer": a.layer, "rule": a.rule, "experts": []}
    t0 = time.time()
    with open(a.out, "wb") as out:
        for e in range(lo, hi + 1):
            raw = np.asarray(mm[base + e * blob: base + (e + 1) * blob])
            g = decode_mxfp8_rows(raw[:FF * rb].reshape(FF, rb), H)
            u = decode_mxfp8_rows(raw[FF * rb:2 * FF * rb].reshape(FF, rb), H)
            dn = decode_mxfp8_rows(raw[2 * FF * rb:].reshape(H, rbd), FF)
            s_gu = np.float32(max(np.abs(g).max(), np.abs(u).max()) / 2688.0)
            s_d = np.float32(np.abs(dn).max() / 2688.0)
            pieces, err = [], {}
            for nm, w, s in (("gate", g, s_gu), ("up", u, s_gu), ("down", dn, s_d)):
                codes, sc, deq = quantize_group(w, s, a.rule)
                pieces.append(C.nvfp4_rows(codes, sc).tobytes())
                n = float(np.linalg.norm(w)); df = float(np.linalg.norm(deq - w))
                err[nm] = {"rel_l2": df / n, "cos": float((w * deq).sum() / (n * np.linalg.norm(deq) + 1e-30))}
            pieces.append(np.array([s_gu, s_gu, s_d, 0], "<f4").tobytes())
            b = b"".join(pieces)
            assert len(b) == 4478992
            out.write(b)
            stats["experts"].append({"expert": e, **err})
            if (e - lo) % 16 == 0:
                print(f"layer {a.layer} expert {e} {time.time() - t0:.0f}s gate {err['gate']['rel_l2']:.4f} down {err['down']['rel_l2']:.4f}", flush=True)
    for nm in ("gate", "up", "down"):
        r = [x[nm]["rel_l2"] for x in stats["experts"]]
        stats[nm] = {"rel_l2_mean": float(np.mean(r)), "rel_l2_max": float(np.max(r)),
                     "cos_mean": float(np.mean([x[nm]["cos"] for x in stats["experts"]]))}
    Path(a.stats).write_text(json.dumps(stats, indent=1))
    print(json.dumps({k: stats[k] for k in ("layer", "rule", "gate", "up", "down")}))


if __name__ == "__main__":
    main()
