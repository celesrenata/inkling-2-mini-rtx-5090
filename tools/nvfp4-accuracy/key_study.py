#!/usr/bin/env python3
"""WS-D P7-3: bounded offline study of NVFP4 key variants against kivi5 (CPU only, numpy). Pre-registration: docs/ws-d-nvfp4-key-study.md.
Imports nvfp4_eval as ne and kv_sweep_quant as kq (not edited). Keys only are varied; V is fp16 (K-only metrics) or NVFP4 f6 r0 (the kivi5 V side).
SPLIT: everything fitted (per-channel mean/sd, query second moment, sink gain/shift, sensitive pairs) uses calibration keys j < n_pos/2 and
calibration queries with position < n_pos/2 of the same visit. Decision metrics use held-out queries (position >= n_pos/2) only.
Run:   key_study.py --run --dump DIR --out OUTDIR [--visits 0,1] [--jobs 8]     (per-visit npz under OUTDIR/raw)
       key_study.py --report --out OUTDIR      (tables, bootstrap, allocation rows and the pre-registered decision)
       key_study.py --selftest | --list
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "2")
import argparse
import json
import sys
import tempfile
import time
import numpy as np
import nvfp4_eval as ne
import kv_sweep_quant as kq
F32 = np.float32
HEADS, KVH, HD, GROUP = ne.HEADS, ne.KV_HEADS, ne.HEAD_DIM, ne.GROUP
SEED, N_BOOT = 0, 1000
# ---------------------------------------------------------------------------------------------------------------------
# Registry (names are the row ids of the pre-registered table)
# ---------------------------------------------------------------------------------------------------------------------
VARIANT_CORES = ["ctr", "aff05", "aff10", "boff", "rowaff", "gain", "qw", "qw+gainq", "aff05+qw+gainq", "aff10+qw+gainq", "aff05+boff",
                 "ctr+sink", "aff05+qw+gainq+sink", "ctr-nocomp"]
BASELINES = [("fp8", "r0"), ("legacy", "r128"), ("f6", "r128"), ("f6", "r0"), ("kivi5", "r0")]
def registry():
    """[(row id, kind, core, domain)]; kind in base|variant."""
    rows = [("%s|%s" % b, "base", b[0], b[1]) for b in BASELINES]
    for dom in ("r0", "r128"):
        rows += [("f6|%s:%s" % (dom, c), "variant", c, dom) for c in VARIANT_CORES]
    return rows
# row bytes (K row shipped, per kv head per position), static table bytes per kv head per visit, reader class, SM120 class (docs/ws-d section rubric)
def k_row_bytes(kind, core):
    return {"fp8": 128, "kivi5": 84}.get(core, 80)
def table_bytes(core):
    t = 0
    if "ctr" in core or "aff" in core:
        t += 512 if "aff" in core else 256
    if "qw" in core:
        t += 256
    return t
def reader_class(core):
    c = core.replace("-nocomp", "").replace("+sink", "")
    if c in ("fp8", "legacy", "f6"):
        return 0
    if c == "kivi5":
        return 9  # separate sealed-group reader, not a class of this rubric
    if "boff" in c:
        return 3
    if c == "rowaff":
        return 2
    if "gain" in c:
        return 1
    return 0
def sm120_class(core):
    c = core.replace("-nocomp", "").replace("+sink", "")
    if c == "kivi5":
        return "not applicable (5-bit integer codes)"
    if c == "fp8":
        return "not E2M1"
    return "partial" if "boff" in c else "native"
# ---------------------------------------------------------------------------------------------------------------------
# Codecs (stored domain float32 [n,8,128] -> dequantized float32)
# ---------------------------------------------------------------------------------------------------------------------
def fit_state(xr_cal, qr_cal):
    """Per-channel statistics of the calibration keys (stored domain) and the query weight, per kv head. fp16 tables."""
    x = xr_cal.astype(np.float64)
    mu = x.mean(0).astype(np.float16).astype(F32)
    sd = x.std(0)
    sd = np.maximum(sd, 1e-3 * sd.mean(-1, keepdims=True))
    st = {"mu": mu}
    for tag, p in (("s05", 0.5), ("s10", 1.0)):
        a = sd ** p
        a = a / np.exp(np.log(a).mean(-1, keepdims=True))
        st[tag] = np.maximum(a.astype(np.float16).astype(F32), F32(2.0 ** -10))
    q = qr_cal.astype(np.float64).reshape(len(qr_cal), KVH, GROUP, HD)
    st["w"] = (q ** 2).mean(axis=(0, 2)).astype(F32)
    return st
def _tokens(core):
    toks = core.replace("-nocomp", "").replace("+sink", "").split("+")
    bad = [t for t in toks if t not in ("ctr", "aff05", "aff10", "boff", "rowaff", "gain", "qw", "gainq", "f6")]
    if bad:
        raise ValueError("unknown token %s in %s" % (bad, core))
    return toks
def apply_codec(core, x, st, exact=False):
    """Dequantized rows for the K row of variant `core` (the base codec is f6). exact=True replaces the E2M1 codec by identity (tests only)."""
    toks = _tokens(core)
    y = np.asarray(x, dtype=F32)
    mu = st["mu"] if any(t in toks for t in ("ctr", "aff05", "aff10")) else None
    s = st["s05"] if "aff05" in toks else (st["s10"] if "aff10" in toks else None)
    w = st["w"]
    if mu is not None:
        y = y - mu
    if s is not None:
        y = (y / s).astype(F32)
        w = w * s * s
    off = F32(0)
    if "boff" in toks:
        m = y.reshape(y.shape[:-1] + (8, 16)).mean(-1)
        mq = (np.sign(m) * ne.E4_VALS32[ne.e4m3_encode_mag(np.abs(m))]).astype(F32)
        off = np.repeat(mq, 16, axis=-1)
    elif "rowaff" in toks:
        off = y.mean(-1, keepdims=True).astype(np.float16).astype(F32)
    r = (y - off).astype(F32)
    if exact:
        dq = r
    elif "qw" in toks:
        wb = np.broadcast_to(w.astype(F32), r.shape).reshape(-1, 16)
        dq = kq.qw_blocks(r.reshape(-1, 16), wb).reshape(r.shape)
    else:
        dq = ne.quantize_rows("f6", r)
    if any(t in toks for t in ("gain", "gainq", "rowaff")):
        wt = w.astype(np.float64) if "gainq" in toks else 1.0
        r64, d64 = r.astype(np.float64), dq.astype(np.float64)
        num, den = (wt * r64 * d64).sum(-1, keepdims=True), (wt * d64 * d64).sum(-1, keepdims=True)
        g = np.where(den > 0, num / np.where(den > 0, den, 1.0), 0.0).astype(np.float16).astype(np.float64)
        dq = (d64 * g).astype(F32)
    dq = (dq + off).astype(F32)
    if s is not None:
        dq = (dq * s).astype(F32)
    if mu is not None:
        dq = (dq + mu).astype(F32)
    return dq
def quant_chunked(fn, x, chunk=4096):
    out = np.empty(x.shape, dtype=F32)
    for a in range(0, len(x), chunk):
        out[a:a + chunk] = fn(x[a:a + chunk])
    return out
# ---------------------------------------------------------------------------------------------------------------------
# Attention pieces (matmul per kv head; same model as ne.eval_arrays / kv_sweep.eval_visit)
# ---------------------------------------------------------------------------------------------------------------------
def qk_logits(qr, key_t):
    """qr [nc,24,128] (rotated like the keys), key_t [8,128,n] -> [nc,24,n] float32 (unscaled q.k)."""
    nc, n = len(qr), key_t.shape[-1]
    out = np.empty((nc, HEADS, n), dtype=F32)
    for g in range(KVH):
        qg = np.ascontiguousarray(qr[:, g * GROUP:(g + 1) * GROUP, :]).reshape(-1, HD)
        out[:, g * GROUP:(g + 1) * GROUP, :] = (qg @ key_t[g]).reshape(nc, GROUP, n)
    return out
def pv(p, v_g):
    """p [nc,24,n], v_g [8,n,128] -> [nc,24,128]."""
    nc, n = p.shape[0], p.shape[2]
    out = np.empty((nc, HEADS, HD), dtype=F32)
    for g in range(KVH):
        out[:, g * GROUP:(g + 1) * GROUP, :] = (np.ascontiguousarray(p[:, g * GROUP:(g + 1) * GROUP, :]).reshape(-1, n) @ v_g[g]).reshape(nc, GROUP, HD)
    return out
def kt_of(dq):
    return np.ascontiguousarray(dq.transpose(1, 2, 0))
def vg_of(v):
    return np.ascontiguousarray(v.transpose(1, 0, 2))
def kl_of(Lref, lzr, sk, Lt, lzt, sk_t, pref):
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(pref > 0, pref * ((Lref - lzr[..., None]) - (Lt - lzt[..., None])), 0.0)
        prs = np.exp((sk - lzr).astype(np.float64))
        return t.sum(-1, dtype=np.float64) + prs * ((sk - lzr) - (sk_t - lzt))
def fit_sink(qk_ref, qk_t, bias, valid, pref, prs_ref, sk, cal):
    """Per query head gain g and sink shift d from calibration queries only. qk_* are scaled q.k [nq,24,n] without bias."""
    ci = np.nonzero(cal)[0]
    P = pref[ci].astype(np.float64)
    a, b = qk_ref[ci].astype(np.float64), np.where(valid[ci][:, None, :], qk_t[ci], 0).astype(np.float64)
    den = (P * b * b).sum(axis=(0, 2))
    g = np.where(den > 0, (P * a * b).sum(axis=(0, 2)) / np.where(den > 0, den, 1.0), 1.0)
    g = np.clip(g, 0.5, 1.5)
    L = np.where(valid[ci][:, None, :], g[None, :, None] * b + bias[ci], -np.inf)
    m = L.max(-1)
    logS = m + np.log(np.exp(L - m[..., None]).sum(-1))
    pr = np.clip(prs_ref[ci], 1e-12, 1 - 1e-12)
    d = (np.log(pr) - np.log1p(-pr) + logS - sk[ci]).mean(0)
    return g.astype(F32), np.clip(d, -3, 3).astype(F32)
def softmax_with_sink(L, sink):
    return ne._softmax_parts(L, sink)
# ---------------------------------------------------------------------------------------------------------------------
# Visit evaluation
# ---------------------------------------------------------------------------------------------------------------------
def load_visit(dump, m, vi):
    v, n, nq = vi["visit"], m["n_pos"], len(m["qpos"])
    rd = lambda suf, dt, shape: np.fromfile(os.path.join(dump, "visit%d_%s" % (v, suf)), dtype=dt).reshape(shape)
    return dict(k=rd("k.f16", "<f2", (n, KVH, HD)), v=rd("v.f16", "<f2", (n, KVH, HD)), q=rd("q.f16", "<f2", (nq, HEADS, HD)),
                r=rd("r.f32", "<f4", (nq, HEADS, m["rel"])), sink=rd("sink.f32", "<f4", (nq, HEADS)),
                table=rd("table.f32", "<f4", (m["rel"], m["extent"])))
def eval_visit(d, m, rows=None, qchunk=8, chunk=4096, log=None, exact_core=False):
    """Returns {row id: {kl, mae, relk, relv [nq,24]; nmse_k, nmse_k_ho [8]; g, d [24] if sink}} for one visit dict."""
    rows = registry() if rows is None else rows
    n, qpos = d["k"].shape[0], np.asarray(m["qpos"])
    nq, half = len(qpos), m["n_pos"] // 2
    cal = qpos < half
    scale = F32(m.get("scale", float(ne.INV_SQRT_128)))
    ne.EXTENT_HOLDER[0] = m["extent"]
    k32, v32, q32, sk32 = d["k"].astype(F32), d["v"].astype(F32), d["q"].astype(F32), d["sink"].astype(F32)
    bias = ne._bias_dense(d["r"], d["table"], qpos, n, m["extent"])
    jj = np.arange(n)[None, :]
    valid = jj <= qpos[:, None]
    dqv = quant_chunked(lambda x: ne.quantize_rows("f6", x), v32, chunk)
    vg16, vgf6 = vg_of(v32), vg_of(dqv)
    # reference (fp16 K, fp16 V), all queries
    kt_ref = kt_of(k32)
    qk_ref = np.empty((nq, HEADS, n), dtype=F32)
    ref_chunks = []
    for a in range(0, nq, qchunk):
        sl = slice(a, min(nq, a + qchunk))
        qk_ref[sl] = qk_logits(q32[sl], kt_ref) * scale
    Lref = np.where(valid[:, None, :], qk_ref + bias, F32(-np.inf)).astype(F32)
    pref, prs_ref, lzr = ne._softmax_parts(Lref, sk32)
    oref = np.concatenate([pv(pref[a:a + qchunk], vg16) for a in range(0, nq, qchunk)])
    del kt_ref
    doms = {}
    def domain(dom):
        if dom not in doms:
            xr = ne.rotate(k32, dom)
            qr = ne.rotate(q32, dom)
            doms[dom] = (xr, qr, fit_state(xr[:half], qr[cal]))
        return doms[dom]
    cache = {}
    results = {}
    t0 = time.time()
    for rid, kind, core, dom in rows:
        xr, qr, st = domain(dom)
        sink_mod = core.endswith("+sink")
        nocomp = core.endswith("-nocomp")
        base_core = core.replace("+sink", "").replace("-nocomp", "")
        ck = (kind, base_core, dom)
        hi_mask = None
        if kind == "base" and core == "kivi5":
            gq = kq.GroupQ(128, 5, True)
            dq = gq.quant_seq(xr, n)
            hi_mask = valid & (jj >= ((qpos // 128) * 128)[:, None])
        elif kind == "base":
            dq = quant_chunked(lambda x: ne.quantize_rows(core, x), xr, chunk)
        else:
            if ck not in cache:
                cache[ck] = quant_chunked(lambda x: apply_codec(base_core, x, st, exact_core), xr, chunk)
            dq = cache[ck]
        dq_eval = (dq - st["mu"]).astype(F32) if nocomp else dq  # negative control drops the constant q.mu term
        nk = ((dq.astype(np.float64) - xr) ** 2).sum(axis=(0, 2)) / np.maximum((xr.astype(np.float64) ** 2).sum(axis=(0, 2)), 1e-30)
        dh, xh = dq[half:].astype(np.float64) - xr[half:], xr[half:].astype(np.float64)
        nk_ho = (dh ** 2).sum(axis=(0, 2)) / np.maximum((xh ** 2).sum(axis=(0, 2)), 1e-30)
        kt = kt_of(dq_eval)
        qk_t = np.empty((nq, HEADS, n), dtype=F32)
        for a in range(0, nq, qchunk):
            sl = slice(a, min(nq, a + qchunk))
            qk_t[sl] = qk_logits(qr[sl], kt) * scale
            if hi_mask is not None:
                qk_hi = qk_logits(qr[sl], kt_of(xr)) * scale
                qk_t[sl] = np.where(hi_mask[sl][:, None, :], qk_hi, qk_t[sl])
        res = dict(nmse_k=nk, nmse_k_ho=nk_ho)
        gh, dh_ = np.ones(HEADS, dtype=F32), np.zeros(HEADS, dtype=F32)
        if sink_mod:
            gh, dh_ = fit_sink(qk_ref, qk_t, bias, valid, pref, prs_ref, sk32.astype(np.float64), cal)
            res["g"], res["d"] = gh, dh_
        Lt = np.where(valid[:, None, :], qk_t * gh[None, :, None] + bias, F32(-np.inf)).astype(F32)
        sk_t = sk32 + dh_[None, :]
        pt, _, lzt = ne._softmax_parts(Lt, sk_t)
        ot16 = np.concatenate([pv(pt[a:a + qchunk], vg16) for a in range(0, nq, qchunk)])
        otf6 = np.concatenate([pv(pt[a:a + qchunk], vgf6) for a in range(0, nq, qchunk)])
        res["relk"] = ne._relerr(ot16, oref)
        res["relv"] = ne._relerr(otf6, oref)
        res["kl"] = kl_of(Lref, lzr, sk32, Lt, lzt, sk_t, pref)
        vm = valid[:, None, :]
        with np.errstate(invalid="ignore"):
            res["mae"] = np.where(vm, np.abs(Lt - Lref), 0).sum(-1, dtype=np.float64) / vm.sum(-1)
        results[rid] = res
        if log:
            log("  %s: median kl %.3e, %.0f s" % (rid, float(np.median(res["kl"])), time.time() - t0))
    return results
def run_visit_file(args):
    dump, out, v = args
    with open(os.path.join(dump, "manifest.json")) as f:
        m = json.load(f)
    vi = [x for x in m["visits"] if x["visit"] == v][0]
    t0 = time.time()
    d = load_visit(dump, m, vi)
    log = lambda s: print("visit %d%s" % (v, s), flush=True)
    res = eval_visit(d, m, log=log)
    os.makedirs(os.path.join(out, "raw"), exist_ok=True)
    arrs = {"names": np.array(list(res)), "qpos": np.array(m["qpos"]), "n_pos": np.array(m["n_pos"])}
    for i, (nm, r) in enumerate(res.items()):
        for k, a in r.items():
            arrs["f%d__%s" % (i, k)] = np.asarray(a, dtype=np.float64)
    np.savez(os.path.join(out, "raw", "visit%d.npz" % v), **arrs)
    print("visit %d done in %.0f s" % (v, time.time() - t0), flush=True)
    return v
# ---------------------------------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------------------------------
def load_raw(out):
    per = {}
    for fn in sorted(os.listdir(os.path.join(out, "raw"))):
        if not fn.endswith(".npz"):
            continue
        z = np.load(os.path.join(out, "raw", fn))
        v = int(fn[5:-4])
        names = [str(s) for s in z["names"]]
        per[v] = {nm: {k: z["f%d__%s" % (i, k)] for k in ("kl", "mae", "relk", "relv", "nmse_k", "nmse_k_ho", "g", "d") if "f%d__%s" % (i, k) in z.files}
                  for i, nm in enumerate(names)}
        qpos, n_pos = z["qpos"], int(z["n_pos"])
    return per, qpos, n_pos
def _agg(per, rid, visits, qmask, key="kl"):
    return float(np.mean([per[v][rid][key][qmask].mean() for v in visits]))
def row_bytes(rid, kind, core):
    return (k_row_bytes(kind, core.replace("+sink", "").replace("-nocomp", "")) + 80) * KVH * 8
def row_fixed(core):
    c = core.replace("+sink", "").replace("-nocomp", "")
    f = table_bytes(c) * KVH * 8
    if core.endswith("+sink"):
        f += 4 * HEADS * 8
    return f
KIVI_FIXED = 4 * 2 ** 20 + 8 * 2 ** 20  # open ring per slot + staging per card (docs/kv-kivi.md, verified there), group metadata is in the per-position bytes
def build_report(out):
    per, qpos, n_pos = load_raw(out)
    visits = sorted(per)
    half = n_pos // 2
    ho, cal = qpos >= half, qpos < half
    rng = np.random.default_rng(SEED)
    reg = {r[0]: r for r in registry()}
    ids = [r for r in reg if r in per[visits[0]]]
    arr = {}
    for rid in ids:
        _, kind, core, dom = reg[rid]
        arr[rid] = {k: np.stack([per[v][rid][k] for v in visits]) for k in ("kl", "relk", "relv", "mae")}  # [visits,nq,24]
    # ---- sanity check on all queries
    sanity = []
    for rid, ref in (("legacy|r128", 3.84e-2), ("kivi5|r0", 2.50e-3)):
        if rid in arr:
            med = float(np.median(arr[rid]["kl"]))
            sanity.append((rid, med, ref, abs(med - ref) / ref))
    # ---- allocation rows (separable by query head: a head's output depends only on its own kv head)
    variant_ids = [r for r in ids if reg[r][1] == "variant" and not reg[r][2].endswith("-nocomp")]
    cal_visits = [v for v in visits if v <= 3]
    def calkl(rid, vs):
        return np.mean([arr[rid]["kl"][visits.index(v)][cal].mean() for v in vs])
    base_id = min(variant_ids, key=lambda r: calkl(r, cal_visits)) if cal_visits else None
    alloc = {}
    if base_id and "fp8|r0" in arr:
        ben = np.zeros((len(visits), KVH))
        for i in range(len(visits)):
            diff = (arr[base_id]["kl"][i][cal] - arr["fp8|r0"]["kl"][i][cal]).sum(0).reshape(KVH, GROUP).sum(-1)
            ben[i] = diff
        order = np.dstack(np.unravel_index(np.argsort(-ben, axis=None), ben.shape))[0]
        pairs5 = [tuple(x) for x in order[:5]]
        vbest = int(np.argmax(ben.sum(1)))
        def build(pairs):
            out_ = {k: arr[base_id][k].copy() for k in arr[base_id]}
            for (i, h) in pairs:
                sl = slice(h * GROUP, (h + 1) * GROUP)
                for k in out_:
                    out_[k][i][:, sl] = arr["fp8|r0"][k][i][:, sl]
            return out_
        alloc["alloc5(%s)" % base_id] = (build(pairs5), row_bytes(base_id, "variant", reg[base_id][2]) + 5 * 48, row_fixed(reg[base_id][2]),
                                          "pairs (visit,kv head) %s" % [(visits[i], int(h)) for i, h in pairs5], reg[base_id][2])
        alloc["alloc-visit1(%s)" % base_id] = (build([(vbest, h) for h in range(KVH)]), row_bytes(base_id, "variant", reg[base_id][2]) + 8 * 48,
                                                row_fixed(reg[base_id][2]), "visit %d promoted; over kivi5 bytes: ineligible" % visits[vbest], reg[base_id][2])
    full = {}
    for rid in ids:
        _, kind, core, dom = reg[rid]
        full[rid] = (arr[rid], row_bytes(rid, kind, core), row_fixed(core) if kind == "variant" else (KIVI_FIXED if core == "kivi5" else 0), "", core)
    for rid, v in alloc.items():
        full[rid] = v
    kivi = arr["kivi5|r0"]
    hv = [i for i, v in enumerate(visits) if v >= 4]
    def metrics(a, mask_v=None):
        vs = range(len(visits)) if mask_v is None else mask_v
        kl = float(np.mean([a["kl"][i][ho].mean() for i in vs]))
        relk = float(np.median(np.concatenate([a["relk"][i][ho].ravel() for i in vs])))
        relv = float(np.median(np.concatenate([a["relv"][i][ho].ravel() for i in vs])))
        p95 = float(np.percentile(np.concatenate([a["relk"][i][ho].ravel() for i in vs]), 95))
        mae = float(np.mean([a["mae"][i][ho].mean() for i in vs]))
        return kl, relk, relv, p95, mae
    mk = metrics(kivi)
    mk47 = metrics(kivi, hv)
    hoi = np.nonzero(ho)[0]
    boots = rng.integers(0, len(hoi), size=(N_BOOT, len(hoi)))
    def per_q_kl(a):
        return np.mean([a["kl"][i][ho].mean(-1) for i in range(len(visits))], axis=0)  # [n_ho]
    kq_k = per_q_kl(kivi)
    table, decision_rows = [], []
    for rid, (a, nbytes, fixed, extra, core) in full.items():
        c = core.replace("+sink", "").replace("-nocomp", "")
        m_all, m47 = metrics(a), metrics(a, hv)
        pq = per_q_kl(a)
        ratios = np.array([pq[b].mean() / kq_k[b].mean() for b in boots])
        r_all, r47 = m_all[0] / mk[0], m47[0] / mk47[0]
        pv_ratio = [float(a["kl"][i][ho].mean() / kivi["kl"][i][ho].mean()) for i in range(len(visits))]
        rc = reader_class(c) if rid not in alloc else max(reader_class(c), 1)
        sm = sm120_class(c) if rid not in alloc else "partial"
        if rid.startswith("alloc"):
            rc = max(rc, 1)
        row = dict(id=rid, kl=m_all[0], kl_ratio=r_all, boot_hi=float(np.percentile(ratios, 97.5)), boot_lo=float(np.percentile(ratios, 2.5)),
                   relk=m_all[1], relk_ratio=m_all[1] / mk[1], relv=m_all[2], p95=m_all[3], mae=m_all[4],
                   kl47_ratio=r47, relk47_ratio=m47[1] / mk47[1], worst_visit=max(pv_ratio), bytes=int(nbytes), fixed=int(fixed), rc=rc, sm=sm, extra=extra)
        row["kind"] = "variant" if (":" in rid or rid.startswith("alloc")) else "baseline"
        ineligible = rid.endswith("ctr-nocomp") or rid.startswith("alloc-visit1")
        crit = dict(
            mem=(nbytes <= 10496 and fixed <= KIVI_FIXED), acc=(r_all <= 0.70 and row["boot_hi"] <= 0.85),
            out=(row["relk_ratio"] <= 0.85), visit=(row["worst_visit"] <= 1.10 and r47 <= 0.70 and row["relk47_ratio"] <= 0.85),
            reader=(rc <= 2 and sm in ("native", "partial") and nbytes <= 10496 and k_row_bytes("v", c) <= 80))
        row["crit"] = crit
        row["eligible"] = bool(row["kind"] == "variant" and not ineligible)
        row["authorize"] = bool(row["eligible"] and all(crit.values()))
        row["accuracy_positive"] = bool(row["eligible"] and crit["acc"] and crit["out"] and crit["visit"])
        table.append(row)
    auth = [r["id"] for r in table if r["authorize"]]
    accpos = [r["id"] for r in table if r["accuracy_positive"] and not r["authorize"]]
    decision = dict(decision="AUTHORIZE" if auth else "CLOSE", authorized=auth, accuracy_positive_not_authorized=accpos, visits=visits,
                    kivi5=dict(agg_kl=mk[0], relk_median=mk[1], relv_median=mk[2], visits47_agg_kl=mk47[0]), alloc_base=base_id, sanity=sanity)
    with open(os.path.join(out, "decision.json"), "w") as f:
        json.dump(dict(decision=decision, rows=table), f, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
    g = lambda x: "%.3e" % x
    L = ["# NVFP4 key study: result (script-generated, `key_study.py --report`)", "",
         "Visits %s; held-out queries %d (position >= %d), calibration queries %d. Source: `raw/visit*.npz` written by `key_study.py --run`." % (visits, ho.sum(), half, cal.sum()), "",
         "## Decision (pre-registered rule, `docs/ws-d-nvfp4-key-study.md`): **%s**" % decision["decision"], ""]
    L += ["Authorized rows: %s" % (auth or "none"), "Accuracy-positive but not authorized: %s" % (accpos or "none"), "",
          "kivi5 (g128b5a|r0, fp16 open group) held-out: agg KL %s, median K-only output error %s, median output error with V f6 %s; visits 4-7 agg KL %s." % (g(mk[0]), g(mk[1]), g(mk[2]), g(mk47[0])), "",
          "Harness sanity (all 64 queries, median KL against the earlier sweep, tolerance 10 %): " + "; ".join("%s %s vs %s (%.1f %%)" % (a_, g(b_), g(c_), 100 * d_) for a_, b_, c_, d_ in sanity), "",
          "## Held-out table (%d queries x 24 heads x %d visits; KL ratio and bootstrap 95 %% interval are against kivi5, 1,000 paired resamples of the held-out queries, seed 0)" % (ho.sum(), len(visits)), "",
          "| row | KL agg | KL / kivi5 [95 % boot] | K-only out err med (ratio) | out err with V f6 | out p95 K-only | MAE | worst visit KL ratio | KL ratio v4-7 | B/pos | fixed B | reader class | SM120 | mem | acc | out | visit | reader | verdict |",
          "|" + "---|" * 19]
    for r in sorted(table, key=lambda r: r["kl"]):
        c = r["crit"]
        L.append("| `%s` | %s | %.3f [%.3f, %.3f] | %s (%.2f) | %s | %s | %s | %.2f | %.2f | %d | %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], g(r["kl"]), r["kl_ratio"], r["boot_lo"], r["boot_hi"], g(r["relk"]), r["relk_ratio"], g(r["relv"]), g(r["p95"]), g(r["mae"]),
            r["worst_visit"], r["kl47_ratio"], r["bytes"], r["fixed"], r["rc"], r["sm"], *("Y" if c[k] else "n" for k in ("mem", "acc", "out", "visit", "reader")),
            "AUTHORIZE" if r["authorize"] else ("baseline" if r["kind"] == "baseline" else ("ineligible" if not r["eligible"] else ("accuracy-positive" if r["accuracy_positive"] else "no")))))
    L += ["", "Reader class: 0 none per key; 1 one scalar per key; 2 per-key offset term (logit fold); 3 eight per-block offsets per key (rank-8 correction); 9 separate sealed-group reader (kivi5). Allocation rows add a second K row type. Classes are by reading (estimate), not measured.", ""]
    L += ["## Per-visit held-out mean KL", "", "| row | " + " | ".join("v%d" % v for v in visits) + " |", "|---|" + "---|" * len(visits)]
    for rid, (a, _, _, _, _) in full.items():
        L.append("| `%s` | %s |" % (rid, " | ".join(g(a["kl"][i][ho].mean()) for i in range(len(visits)))))
    L += ["", "## K NMSE (all keys vs held-out keys j >= %d), median over visits and kv heads" % half, "", "| row | NMSE all keys | NMSE keys >= half |", "|---|---|---|"]
    for rid in ids:
        L.append("| `%s` | %s | %s |" % (rid, g(np.median([per[v][rid]["nmse_k"] for v in visits])), g(np.median([per[v][rid]["nmse_k_ho"] for v in visits]))))
    sinks = [rid for rid in ids if "g" in per[visits[0]][rid]]
    if sinks:
        L += ["", "## Sink compensation fitted on calibration queries (mean over 24 heads and visits)", "", "| row | mean gain g | mean sink shift d |", "|---|---|---|"]
        for rid in sinks:
            L.append("| `%s` | %.4f | %.4f |" % (rid, np.mean([per[v][rid]["g"].mean() for v in visits]), np.mean([per[v][rid]["d"].mean() for v in visits])))
    L += ["", "## Allocation experiment", "", "Base (lowest calibration-half agg KL over visits 0-3): `%s`." % base_id]
    for rid, (_, nb, fx, extra, _) in alloc.items():
        L.append("- `%s`: %d B/pos, %s" % (rid, nb, extra))
    L += ["", "## Calibration-half KL (labelled calibration, not a result)", "", "| row | agg KL calibration queries |", "|---|---|"]
    for rid in ids:
        L.append("| `%s` | %s |" % (rid, g(float(np.mean([per[v][rid]["kl"][cal].mean() for v in visits])))))
    L += ["", "## Median KL over all queries (informational, added after the first result was seen: comparable with `docs/kv-format-sweep.md`; includes calibration queries, so in-sample for fitted rows)", "",
          "| row | median KL | median K-only output error |", "|---|---|---|"]
    for rid in ids:
        L.append("| `%s` | %s | %s |" % (rid, g(float(np.median(arr[rid]["kl"]))), g(float(np.median(arr[rid]["relk"])))))
    with open(os.path.join(out, "report.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(out, "table.csv"), "w") as f:
        f.write("id,kl,kl_ratio,boot_lo,boot_hi,relk,relk_ratio,relv,p95,mae,worst_visit_ratio,kl47_ratio,bytes,fixed,reader_class,sm120,authorize\n")
        for r in table:
            f.write("%s,%.6e,%.4f,%.4f,%.4f,%.6e,%.4f,%.6e,%.6e,%.6e,%.4f,%.4f,%d,%d,%s,%s,%s\n" % (
                r["id"], r["kl"], r["kl_ratio"], r["boot_lo"], r["boot_hi"], r["relk"], r["relk_ratio"], r["relv"], r["p95"], r["mae"], r["worst_visit"], r["kl47_ratio"], r["bytes"], r["fixed"], r["rc"], r["sm"], r["authorize"]))
    print("decision:", decision["decision"], auth)
    return decision
# ---------------------------------------------------------------------------------------------------------------------
# Selftest
# ---------------------------------------------------------------------------------------------------------------------
_failed = []
def check(name, ok, detail=""):
    print("%s: %s%s" % (name, "PASS" if ok else "FAIL", (" (" + detail + ")") if detail and not ok else ""))
    if not ok:
        _failed.append(name)
def selftest():
    rng = np.random.default_rng(5)
    x = (rng.standard_normal((64, KVH, HD)) * rng.uniform(0.2, 3, (1, KVH, HD)) + rng.standard_normal((1, KVH, HD)) * 2).astype(F32)
    q = rng.standard_normal((8, HEADS, HD)).astype(F32)
    st = fit_state(x, q)
    check("tables are fp16-representable", bool(np.all(st["mu"] == st["mu"].astype(np.float16).astype(F32)) and np.all(st["s05"] == st["s05"].astype(np.float16).astype(F32))))
    check("smoothing scale has unit geometric mean (fp16 tolerance)", bool(np.all(np.abs(np.log(st["s10"].astype(np.float64)).mean(-1)) < 5e-3)))
    for core in ("ctr", "aff05", "aff10", "boff", "rowaff", "aff05+boff", "qw", "gain", "aff05+qw+gainq", "ctr+sink"):
        ex = apply_codec(core, x, st, exact=True)
        tol = 5e-3 if "gain" in core or "rowaff" in core else 2e-3
        check("exact-core inverse of the transform: " + core, bool(np.max(np.abs(ex - x)) <= tol * np.max(np.abs(x))), "max err %.3e" % np.max(np.abs(ex - x)))
    base = apply_codec("qw", x, st)
    check("plain f6 chain equals ne.quantize_rows f6", bool(np.array_equal(apply_codec("f6", x, st), ne.quantize_rows("f6", x))))
    check("qw is not worse than f6 in weighted SSE", float((st["w"] * (base - x) ** 2).sum()) <= float((st["w"] * (ne.quantize_rows("f6", x) - x) ** 2).sum()) * (1 + 1e-9))
    e_f6 = ((apply_codec("f6", x, st) - x) ** 2).sum()
    e_ctr = ((apply_codec("ctr", x, st) - x) ** 2).sum()
    check("centering helps on data with a large channel mean", float(e_ctr) < float(e_f6), "%.3e vs %.3e" % (e_ctr, e_f6))
    mq = apply_codec("boff", x, st)
    check("boff keeps finite values and row <= 80 B accounting", bool(np.isfinite(mq).all()) and k_row_bytes("variant", "boff") == 80)
    check("byte accounting: kivi5 10,496 and nvfp4 10,240 per position", (84 + 80) * 64 == 10496 and (80 + 80) * 64 == 10240)
    check("registry size", len(registry()) == 5 + 2 * len(VARIANT_CORES))
    check("tokens reject unknown", _raises(lambda: _tokens("zzz")))
    # qk matmul = ne einsum
    key = rng.standard_normal((50, KVH, HD)).astype(F32)
    ref = np.einsum("qgch,kgh->qgck", q.reshape(8, KVH, GROUP, HD), key).reshape(8, HEADS, 50)
    check("qk_logits equals the einsum", bool(np.allclose(qk_logits(q, kt_of(key)), ref, rtol=1e-4, atol=1e-4)))
    # end to end on a synthetic dump, cross-checked against kv_sweep.eval_visit
    import kv_sweep as ks
    with tempfile.TemporaryDirectory() as td:
        m, _ = ne.write_synthetic_dump(td, n_pos=600, n_visits=1, n_q=16, extent=64)
        d = load_visit(td, m, m["visits"][0])
        res = eval_visit(d, m, qchunk=4)
        for ours, theirs in (("f6|r128", "f6/fp16|r128"), ("kivi5|r0", "g128b5a/fp16|r0"), ("legacy|r128", "legacy/fp16|r128")):
            kv = ks.eval_visit(d, m, [theirs], regions=False)[theirs]["kl"]
            check("KL cross-check against kv_sweep: " + ours, bool(np.allclose(res[ours]["kl"], kv, rtol=2e-3, atol=1e-7)),
                  "max rel diff %.3e" % np.max(np.abs(res[ours]["kl"] - kv) / np.maximum(kv, 1e-12)))
        check("fp8 K has lower KL than f6", float(res["fp8|r0"]["kl"].mean()) < float(res["f6|r0"]["kl"].mean()))
        check("every row finite", all(np.isfinite(v["kl"]).all() and np.isfinite(v["relk"]).all() for v in res.values()))
        check("sink compensation is fitted (g, d present) and finite", "g" in res["f6|r0:ctr+sink"] and bool(np.isfinite(res["f6|r0:ctr+sink"]["d"]).all()))
        check("negative control (drop q.mu) is worse than centering with the exact constant",
              float(res["f6|r0:ctr-nocomp"]["kl"].mean()) > float(res["f6|r0:ctr"]["kl"].mean()))
        # exact core: transforms alone give KL ~ 0 for the legal variants and a big KL for the control
        ex = eval_visit(d, m, [r for r in registry() if r[1] == "variant" and r[3] == "r0" and r[2] in ("ctr", "aff05", "aff10", "boff", "ctr-nocomp")], qchunk=4, exact_core=True)
        check("exact core: ctr/aff/boff reproduce the reference logits (KL < 1e-7, fp32 rounding)", all(float(ex["f6|r0:" + c]["kl"].max()) < 1e-7 for c in ("ctr", "aff05", "aff10", "boff")),
              str({c: float(ex["f6|r0:" + c]["kl"].max()) for c in ("ctr", "aff05", "aff10", "boff")}))
        check("exact core: dropping q.mu breaks the sink model (KL > 1e-6)", float(ex["f6|r0:ctr-nocomp"]["kl"].mean()) > 1e-6)
        # report stage on a tiny synthetic raw dir
        out = os.path.join(td, "out")
        os.makedirs(os.path.join(out, "raw"))
        arrs = {"names": np.array(list(res)), "qpos": np.array(m["qpos"]), "n_pos": np.array(m["n_pos"])}
        for v in range(8):
            for i, (nm, r) in enumerate(res.items()):
                for k, a in r.items():
                    arrs["f%d__%s" % (i, k)] = np.asarray(a, dtype=np.float64)
            np.savez(os.path.join(out, "raw", "visit%d.npz" % v), **arrs)
        dec = build_report(out)
        check("report stage runs and writes the decision", os.path.exists(os.path.join(out, "report.md")) and dec["decision"] in ("AUTHORIZE", "CLOSE"))
    print("selftest: %s" % ("FAILED " + ", ".join(_failed) if _failed else "all passed"))
    return 1 if _failed else 0
def _raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump"); ap.add_argument("--out"); ap.add_argument("--visits"); ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--run", action="store_true"); ap.add_argument("--report", action="store_true")
    ap.add_argument("--selftest", action="store_true"); ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.list:
        for r in registry():
            print(r[0])
        return 0
    if a.run:
        if not (a.dump and a.out):
            ap.error("--run needs --dump and --out")
        with open(os.path.join(a.dump, "manifest.json")) as f:
            m = json.load(f)
        vs = [int(x) for x in a.visits.split(",")] if a.visits else [x["visit"] for x in m["visits"]]
        os.makedirs(a.out, exist_ok=True)
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(min(a.jobs, len(vs))) as pool:
            pool.map(run_visit_file, [(a.dump, a.out, v) for v in vs], chunksize=1)
    if a.report:
        if not a.out:
            ap.error("--report needs --out")
        build_report(a.out)
    return 0
if __name__ == "__main__":
    sys.exit(main())
