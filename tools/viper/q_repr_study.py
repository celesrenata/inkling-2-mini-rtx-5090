"""Viper V4: how much attention error does a narrow query representation add on top of the stored f6 NVFP4 keys?

Reads the real 32K dump of tools/nvfp4-accuracy (host only, private) and models the QK of mma.kind::mxf4nvf4 with the
query as one or more E2M1 / E0M3 terms against the stored keys (f6 writer, r128 rotation, dequantised exactly: the
block scales of both operands multiply inside the MMA and the sum runs in fp32, which an fp32 dot of the dequantised
values reproduces up to summation order). Values are shared (stored f6 V, exact) so only the QK path differs.

Reference = the production reader's arithmetic: fp16 query (rotated) . stored key. Reported per (visit, query position,
query head): mean absolute logit error, KL(p_ref || p_cand) over keys + sink (the output-weight distribution), relative
attention-output error. Production's own quantisation error (fp16 K,V reference vs f6 K,V) is reported for scale.

  uv run --with numpy python tools/viper/q_repr_study.py --dump DIR [--visits 0,2,7] [--every 4]
"""
import argparse, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "nvfp4-accuracy"))
import nvfp4_eval as ev  # noqa: E402

F32 = np.float32


def blocks16(x):
    return x.reshape(-1, 16).astype(F32)


def q_e2m1(x):
    """One E2M1 term with an E4M3 scale a block of 16 (the shipped writer's rule): returns dequantised values."""
    dq, _, _ = ev.legacy_blocks(blocks16(x))
    return dq.reshape(x.shape)


def q_e0m3(x):
    """One E0M3 term (signed magnitude 0..7) with an E4M3 block scale: scale = e4m3(amax / 7)."""
    xb = blocks16(x)
    sc = ev.e4m3_encode_mag(np.maximum(np.abs(xb).max(axis=1), ev.SCALE_FLOOR_DIV6 * 6 / 7) / F32(7))
    s = ev.E4_VALS32[sc]
    codes = np.clip(np.rint(xb / s[:, None]), -7, 7)
    return (codes * s[:, None]).reshape(x.shape).astype(F32)


def q_fp8(x):
    return ev.fp8_roundtrip(x.astype(F32))


def terms(x, quant, n):
    """Sum of n residual terms: t1 = Q(x), t2 = Q(x - t1), ..."""
    acc = np.zeros_like(x, dtype=F32)
    for _ in range(n):
        acc = acc + quant(x - acc)
    return acc


CANDIDATES = {
    "fp16 q (reference)": lambda x: x,
    "fp8 q (per element)": q_fp8,
    "e2m1 x1": lambda x: terms(x, q_e2m1, 1),
    "e2m1 x2": lambda x: terms(x, q_e2m1, 2),
    "e2m1 x3": lambda x: terms(x, q_e2m1, 3),
    "e0m3 x1": lambda x: terms(x, q_e0m3, 1),
    "e0m3 x2": lambda x: terms(x, q_e0m3, 2),
}


def attention(qv, kq, vq, r, sink, table, p, scale, extent):
    """qv [24,128]; kq, vq [n_pos,8,128] (stored domain); returns logits [24, p+1], probs incl. sink mass, out [24,128]."""
    n = p + 1
    logits = np.empty((24, n), dtype=np.float64)
    for g in range(8):
        logits[3 * g:3 * g + 3] = scale * (qv[3 * g:3 * g + 3].astype(np.float64) @ kq[:n, g].astype(np.float64).T)
    lo = max(0, p - extent + 1)
    d = p - np.arange(lo, n)
    bias = r.astype(np.float64) @ table[:, d].astype(np.float64)  # [24, n - lo]
    logits[:, lo:] += bias
    m = np.maximum(logits.max(axis=1), sink)
    e = np.exp(logits - m[:, None])
    den = e.sum(axis=1) + np.exp(sink - m)
    prob = e / den[:, None]
    out = np.empty((24, 128))
    for g in range(8):
        out[3 * g:3 * g + 3] = prob[3 * g:3 * g + 3] @ vq[:n, g].astype(np.float64)
    return logits, prob, out


def kl(pr, pc, sr, sc, lr, lc):
    """KL(p_ref || p_cand) over keys + sink, rows are query heads."""
    m_r = np.maximum(lr.max(axis=1), sr)
    m_c = np.maximum(lc.max(axis=1), sc)
    er, ec = np.exp(lr - m_r[:, None]), np.exp(lc - m_c[:, None])
    zr, zc = er.sum(axis=1) + np.exp(sr - m_r), ec.sum(axis=1) + np.exp(sc - m_c)
    pr_, pc_ = er / zr[:, None], ec / zc[:, None]
    ps_r, ps_c = np.exp(sr - m_r) / zr, np.exp(sc - m_c) / zc
    t = np.where(pr_ > 0, pr_ * (np.log(np.maximum(pr_, 1e-300)) - np.log(np.maximum(pc_, 1e-300))), 0).sum(axis=1)
    return t + ps_r * (np.log(ps_r) - np.log(ps_c))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", required=True)
    ap.add_argument("--visits", default="0,2,7")
    ap.add_argument("--every", type=int, default=4)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    m, vis = ev.read_dump(args.dump)
    ids = [int(x) for x in args.visits.split(",")]
    scale = float(m["scale"])
    extent = m["extent"]
    rows = {name: dict(ll=[], kl=[], out=[]) for name in CANDIDATES}
    prod = dict(ll=[], kl=[], out=[])
    for v in vis:
        if v["info"]["visit"] not in ids:
            continue
        k16 = v["k"].astype(F32)
        v16 = v["v"].astype(F32)
        kr = ev.rotate(k16, "r128")
        kq = ev.quantize_rows("f6", kr)                 # stored keys, rotated domain
        vq = ev.quantize_rows("f6", v16)                # stored values
        for i, p in enumerate(m["qpos"]):
            if i % args.every:
                continue
            qrot = ev.rotate(v["q"][i].astype(F32), "r128")  # [24,128]
            r, sink, table = v["r"][i], v["sink"][i], v["table"]
            l_ref, _, o_ref = attention(qrot, kq, vq, r, sink, table, p, scale, extent)
            # production error against the true fp16 model
            l_t, _, o_t = attention(v["q"][i].astype(F32), k16, v16, r, sink, table, p, scale, extent)
            prod["ll"].append(np.abs(l_ref - l_t).mean(axis=1))
            prod["kl"].append(kl(None, None, sink, sink, l_t, l_ref))
            prod["out"].append(np.linalg.norm(o_ref - o_t, axis=1) / np.linalg.norm(o_t, axis=1))
            for name, fn in CANDIDATES.items():
                qc = fn(qrot)
                l_c, _, o_c = attention(qc, kq, vq, r, sink, table, p, scale, extent)
                rows[name]["ll"].append(np.abs(l_c - l_ref).mean(axis=1))
                rows[name]["kl"].append(kl(None, None, sink, sink, l_ref, l_c))
                rows[name]["out"].append(np.linalg.norm(o_c - o_ref, axis=1) / np.linalg.norm(o_ref, axis=1))
        print("visit", v["info"]["visit"], "layer", v["info"]["layer"], "done", flush=True)

    def stat(a):
        a = np.concatenate(a)
        return np.median(a), np.percentile(a, 95), a.mean()
    lines = ["| candidate | mean abs logit err (median / p95) | KL (median / p95 / mean) | output rel err (median / p95) | MMAs per 16x8x64 (K=128) |",
             "|---|---|---|---|---|"]
    mma = {"fp16 q (reference)": "8 HMMA k16", "fp8 q (per element)": "-", "e2m1 x1": "2", "e2m1 x2": "4", "e2m1 x3": "6", "e0m3 x1": "2", "e0m3 x2": "4"}
    s = stat(prod["ll"]), stat(prod["kl"]), stat(prod["out"])
    lines.append("| (production f6 K,V vs fp16 K,V, for scale) | %.4g / %.4g | %.3g / %.3g / %.3g | %.3g / %.3g | |" %
                 (s[0][0], s[0][1], s[1][0], s[1][1], s[1][2], s[2][0], s[2][1]))
    for name in CANDIDATES:
        a, b, c = stat(rows[name]["ll"]), stat(rows[name]["kl"]), stat(rows[name]["out"])
        lines.append("| %s | %.4g / %.4g | %.3g / %.3g / %.3g | %.3g / %.3g | %s |" % (name, a[0], a[1], b[0], b[1], b[2], c[0], c[1], mma[name]))
    text = "\n".join(lines)
    print(text)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
