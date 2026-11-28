#!/usr/bin/env python3
"""Offline KV-cache format sweep for Inkling 2 Mini: attention evaluator, sharded driver, mixed-precision proxy, report (CPU, numpy).
Imports nvfp4_eval as ne (not edited) and kv_sweep_quant as kq (the quantizers and their exact byte accounting).

ATTENTION MODEL (same as nvfp4_eval.py, checked against ne.eval_arrays in --selftest). For query head h (kv head h//3) at sampled
position p: logit_j = (1/sqrt(128)) q.k_j + (p-j < extent ? r.table[:, p-j] : 0) for keys j <= p; softmax over the keys AND a per-head
sink logit (the sink only enters the denominator, ne._softmax_parts); o = sum_j p_j v_j. The relative bias and the sink are modelled.
OMITTED: the output gate (a per-element sigmoid, identical for the fp16 reference and the tested output). Because the sink breaks
shift invariance (softmax(L + c) with a finite sink is not softmax(L)), any key transform that moves the logits by a constant
(centering) must restore the mean exactly; kq's '+ctr' does (dq(k-mu)+mu), and the selftest 'sink matters' shows the failure mode.
Reference is fp16 (the dump). One evaluation of a format on a visit returns, per (sampled query, query head): rel (relative output
error), kl (KL(p_ref||p) over keys+sink), mae (mean |logit error|), rel_first64/rel_near/rel_rest (oracle substitution: the format is
applied only to keys and values in the region, fp16 elsewhere), and per kv head nmse_k (stored/rotated domain) and nmse_v.

QUERY-DEPENDENT KEY SETS. A format name may carry a tail after '|rot':
  <fmt>+rec<N>f8 | +rec<N>f16 | +rec<N>f8kv | +rec<N>f16kv   recent-key mirror: keys with p-j < N are read from a second store
     (fp8 per element or fp16, rotated like K); with 'kv' the values of those keys are mirrored too. Each key is read once from one
     store: logits = where(p-j<N, L_hi, L_lo). Extra bytes = ring N*128*width (K) [+ same for V] per kv head per visit.
  KIVI K-only/K+V group formats (kq.GroupQ) use fp16 keys for j >= (p//G)*G (the open group); this is the same mask mechanism.
Mixed precision (mixed_proxy): visits are evaluated independently, so the proxy (sum over visits of each visit's median error) is
additive and cannot see error propagation between the 8 visits.
Run:   kv_sweep.py --synthetic-dump DIR [--synthetic-n-pos N] [--synthetic-n-visits V]
       kv_sweep.py --dump DIR --raw RAWDIR --visits 0,1 (--set stage1|stage2 | --formats a,b) [--heldout] [--kivi-shortlist k1,k2]
       kv_sweep.py --report --raw RAWDIR --out OUTDIR
       kv_sweep.py --list-set stage1 | --selftest
"""
import argparse
import csv
import json
import os
import re
import sys
import tempfile
import time
import numpy as np
import nvfp4_eval as ne
import kv_sweep_quant as kq

F32 = np.float32
HEADS, KVH, HD, GROUP = ne.HEADS, ne.KV_HEADS, ne.HEAD_DIM, ne.GROUP
VISIT_HEADS = KVH  # bytes per position are summed over 8 kv heads x 8 visits
METRICS = ("rel", "kl", "mae", "rel_first64", "rel_near", "rel_rest")
_REC_RE = re.compile(r"^(.*\|r(?:0|128))\+rec(\d+)(f8|f16)(kv)?$")
_fp8 = kq.make_row("fp8")
# ---------------------------------------------------------------------------------------------------------------------
# Evaluated format = kq format + optional recent-key mirror
# ---------------------------------------------------------------------------------------------------------------------
class EvalFmt:
    def __init__(self, name):
        m = _REC_RE.match(name)
        self.base = kq.parse_format(m.group(1) if m else name)
        self.rec = (int(m.group(2)), m.group(3), bool(m.group(4))) if m else None
        if self.rec and self.base.kq.kind == "group":
            raise ValueError("recent mirror on a KIVI format is not supported: " + name)
        self.name = self.base.name + ("+rec%d%s%s" % (self.rec[0], self.rec[1], "kv" if self.rec[2] else "") if m else "")
        if self.name != name:
            raise ValueError("non-canonical name %s (canonical %s)" % (name, self.name))
        b = self.base
        self.pos_units = KVH * 8  # kv heads x visits
        self.exact_pos = int(round(b.bytes_per_pos()))
        self.shipped_pos = int(round((b.kq.shipped_bytes + b.vq.shipped_bytes) * self.pos_units))
        self.ring_bytes = 0
        if self.rec:
            n, hi, kv = self.rec
            self.ring_bytes = n * HD * (1 if hi == "f8" else 2) * (2 if kv else 1) * self.pos_units
        # fixed (context independent) cost: centering means / codebooks per visit, KIVI open buffer per head per visit
        self.fixed_bytes = int(round(b.fixed_visit_bytes * 8 + b.open_buffer_bytes * self.pos_units))
        self.calib = ("held-out" if b.cal == "even" else "in-sample") if b.cal else "-"

    def amortized_ring(self, ctx_len):
        return self.ring_bytes / float(ctx_len)

def tail_mask(f, qpos, n):
    """[n_q, n] bool: keys read from the hi store for each query (subset of the valid keys), or None."""
    qpos = np.asarray(qpos)
    jj = np.arange(n)[None, :]
    valid = jj <= qpos[:, None]
    if f.base.kq.kind == "group":
        return valid & (jj >= ((qpos // f.base.kq.G) * f.base.kq.G)[:, None])
    if f.rec:
        return valid & ((qpos[:, None] - jj) < f.rec[0])
    return None
# ---------------------------------------------------------------------------------------------------------------------
# Evaluator
# ---------------------------------------------------------------------------------------------------------------------
def _quant_chunked(quant, x, chunk):
    out = np.empty(x.shape, dtype=F32)
    for a in range(0, len(x), chunk):
        out[a:a + chunk] = quant(x[a:a + chunk], a)
    return out

def eval_visit(d, m, names, qchunk=8, chunk=4096, regions=True, progress=None, skip=()):
    """Evaluate formats on one visit dict d (k,v,q,r,sink,table as read from the dump). Returns {name: {metric: array}}.
    The fp16 reference (logits, softmax, output) is computed once per query chunk and cached for all formats."""
    ne.EXTENT_HOLDER[0] = m["extent"]
    n, qpos = d["k"].shape[0], np.asarray(m["qpos"])
    n_q = len(qpos)
    k32, v32, q32, sk32 = d["k"].astype(F32), d["v"].astype(F32), d["q"].astype(F32), d["sink"].astype(F32)
    scale = F32(m.get("scale", float(ne.INV_SQRT_128)))
    bias = ne._bias_dense(d["r"], d["table"], qpos, n, m["extent"])
    jj = np.arange(n)[None, :]
    valid = jj <= qpos[:, None]
    dist = qpos[:, None] - jj
    rmasks = {nm: fn(valid, dist, jj) for nm, fn in ne.standard_regions().items()} if regions else {}
    chunks = [slice(a, min(n_q, a + qchunk)) for a in range(0, n_q, qchunk)]

    def logits(qr, key, sl):
        L = np.einsum("qgch,kgh->qgck", qr.reshape(len(qr), KVH, GROUP, HD), key).reshape(len(qr), HEADS, n)
        return (L * scale + bias[sl]).astype(F32)
    ref = []
    for sl in chunks:
        Lr = np.where(valid[sl][:, None, :], logits(q32[sl], k32, sl), F32(-np.inf))
        pr, prs, lz = ne._softmax_parts(Lr, sk32[sl])
        ref.append((Lr, pr, prs, lz, ne._out(pr, v32)))
    results = {}
    for name in names:
        if name in skip:
            continue
        if progress:
            progress(name)
        f = EvalFmt(name)
        b = f.base
        ctx = {}
        if b.cal:
            ctx["w"] = kq.calib_weights(ne.rotate(q32, b.krot), b.cal)
        xr = b.prepare_k(k32, ctx)
        if b.kq.kind == "group":
            dqk = b.kq.quant_seq(xr, n)
        else:
            def qk(x, a):
                ctx["pos0"] = a
                return b.kq.quant(x, ctx)
            dqk = _quant_chunked(qk, xr, chunk)
        dqv = _quant_chunked(lambda x, a: b.quant_v(x, {"pos0": a}), v32, chunk)
        nk = ((dqk.astype(np.float64) - xr) ** 2).sum(axis=(0, 2)) / np.maximum((xr.astype(np.float64) ** 2).sum(axis=(0, 2)), 1e-30)
        nv = ((dqv.astype(np.float64) - v32) ** 2).sum(axis=(0, 2)) / np.maximum((v32.astype(np.float64) ** 2).sum(axis=(0, 2)), 1e-30)
        hm_all = tail_mask(f, qpos, n)
        hi_k = hi_v = None
        if f.base.kq.kind == "group":
            hi_k = xr
        elif f.rec:
            hi_k = xr if f.rec[1] == "f16" else _quant_chunked(lambda x, a: _fp8.quant(x), xr, chunk)
            if f.rec[2]:
                hi_v = v32 if f.rec[1] == "f16" else _quant_chunked(lambda x, a: _fp8.quant(x), v32, chunk)
        dv_lo = dqv - v32
        dv_hi = None if hi_v is None else hi_v - v32

        def out_v(p, hm, lo, hi):
            if hi is None:
                return ne._out(p, lo)
            return ne._out(np.where(hm, F32(0), p), lo) + ne._out(np.where(hm, p, F32(0)), hi)
        res = {k: np.zeros((n_q, HEADS)) for k in METRICS if regions or not k.startswith("rel_")}
        res["nmse_k"], res["nmse_v"] = nk, nv
        for sl, (Lref, pref, _, lzr, oref) in zip(chunks, ref):
            qs, sk = q32[sl], sk32[sl]
            Lt = np.where(valid[sl][:, None, :], logits(ne.rotate(qs, b.krot), dqk, sl), F32(-np.inf))
            hm = None
            if hm_all is not None:
                hm = hm_all[sl][:, None, :]
                Lt = np.where(hm, logits(ne.rotate(qs, b.krot), hi_k, sl), Lt)
            pt, pts, lzt = ne._softmax_parts(Lt, sk)
            ot = out_v(pt, hm, dqv, hi_v)
            res["rel"][sl] = ne._relerr(ot, oref)
            vm = valid[sl][:, None, :]
            with np.errstate(invalid="ignore"):
                res["mae"][sl] = np.where(vm, np.abs(Lt - Lref), 0).sum(-1, dtype=np.float64) / vm.sum(-1)
            with np.errstate(divide="ignore", invalid="ignore"):
                t = np.where(pref > 0, pref * ((Lref - lzr[..., None]) - (Lt - lzt[..., None])), 0.0)
                prs = np.exp((sk - lzr).astype(np.float64))
                res["kl"][sl] = t.sum(-1, dtype=np.float64) + prs * ((sk - lzr) - (sk - lzt))
            for rg, mk in rmasks.items():
                mq = mk[sl][:, None, :]
                pc, _, _ = ne._softmax_parts(np.where(mq, Lt, Lref), sk)
                pm = np.where(mq, pc, F32(0))
                oc = ne._out(pc, v32) + out_v(pm, hm, dv_lo, dv_hi)
                res["rel_" + rg][sl] = ne._relerr(oc, oref)
        results[name] = res
    return results
# ---------------------------------------------------------------------------------------------------------------------
# Held-out, Pareto, mixed precision
# ---------------------------------------------------------------------------------------------------------------------
def pareto_indices(points):
    """points: list of (bytes, metric), lower is better in both. Indices of the non-dominated points (strict improvements only)."""
    order = sorted(range(len(points)), key=lambda i: (points[i][0], points[i][1]))
    keep, best = [], np.inf
    for i in order:
        if points[i][1] < best:
            keep.append(i)
            best = points[i][1]
    return keep

def mixed_proxy(per_visit, base_fmt, hi_fmt):
    """per_visit: {visit: {fmt: results}}. Visit v uses K from hi_fmt (fp8-K, V as base) when its assignment bit is 1, else base_fmt.
    Proxy (additive over visits): rel_sum = sum_v median over (queries x heads) of rel; kl_sum likewise with kl.
    bytes/position = sum over visits of 8 kv heads x (K+V bytes of the chosen format), exact and shipped (80 B NVFP4 rows)."""
    visits = sorted(per_visit)
    fb, fh = EvalFmt(base_fmt), EvalFmt(hi_fmt)
    med = lambda fmt, met: np.array([np.median(per_visit[v][fmt][met]) for v in visits])
    rel_b, rel_h, kl_b, kl_h = med(base_fmt, "rel"), med(hi_fmt, "rel"), med(base_fmt, "kl"), med(hi_fmt, "kl")
    ex_b, ex_h = fb.base.kv_bytes() * KVH, fh.base.kv_bytes() * KVH
    sh_b, sh_h = (fb.base.kq.shipped_bytes + fb.base.vq.shipped_bytes) * KVH, (fh.base.kq.shipped_bytes + fh.base.vq.shipped_bytes) * KVH
    promote = [dict(visit=v, d_rel=float(rel_h[i] - rel_b[i]), d_kl=float(kl_h[i] - kl_b[i]), d_shipped=sh_h - sh_b, d_exact=ex_h - ex_b)
               for i, v in enumerate(visits)]
    nv = len(visits)
    rows = []
    for a in range(2 ** nv):
        bits = np.array([(a >> i) & 1 for i in range(nv)], dtype=bool)
        rows.append(dict(assign="".join("F" if x else "n" for x in bits), n_fp8k=int(bits.sum()),
                         rel_sum=float(np.where(bits, rel_h, rel_b).sum()), kl_sum=float(np.where(bits, kl_h, kl_b).sum()),
                         exact=int(np.where(bits, ex_h, ex_b).sum()), shipped=int(np.where(bits, sh_h, sh_b).sum())))
    rows.sort(key=lambda r: (r["shipped"], r["rel_sum"]))
    pr = set(pareto_indices([(r["shipped"], r["rel_sum"]) for r in rows]))
    pk = set(pareto_indices([(r["shipped"], r["kl_sum"]) for r in rows]))
    for i, r in enumerate(rows):
        r["pareto_rel"], r["pareto_kl"] = i in pr, i in pk
    return dict(base=base_fmt, hi=hi_fmt, promote=promote, table=rows)
# ---------------------------------------------------------------------------------------------------------------------
# Format sets
# ---------------------------------------------------------------------------------------------------------------------
def rec_formats():
    out = []
    for b in ("legacy", "mse", "f6"):
        core = "%s/%s|r128" % (b, b)
        out += ["%s+rec%df8" % (core, n) for n in (256, 1024, 4096)]
        out += ["%s+rec1024f16" % core, "%s+rec1024f8kv" % core]
    return out

def stage1_formats():
    """Item formats (baselines, gain/ctr/gainq/qw/vgain, asym K+V matrix, K-only KIVI matrix) + k8v4/fp8-K + recent mirrors."""
    names = kq.all_formats() + ["fp8/legacy|r0", "fp8/f6|r0", "fp8/legacy|r128", "fp8/f6|r128"] + rec_formats()
    return list(dict.fromkeys(names))

def stage2_formats(shortlist):
    out = []
    for k in shortlist:
        if "/" not in k:
            k = "%s/fp16|r0" % k
        for v in ("legacy", "f6", "i4s16e", "i3s16e"):
            out.append(kq.kivi_kv(k, v).name)
    return list(dict.fromkeys(out))

def named_set(name, shortlist=(), heldout=False):
    names = stage1_formats() if name == "stage1" else stage2_formats(shortlist) if name == "stage2" else None
    if names is None:
        raise ValueError("unknown set " + name)
    return names if heldout else [n for n in names if "@cal-even" not in n]
# ---------------------------------------------------------------------------------------------------------------------
# Raw per-visit shards
# ---------------------------------------------------------------------------------------------------------------------
def raw_path(rawdir, visit):
    return os.path.join(rawdir, "visit%d.npz" % visit)

def load_raw_visit(path):
    z = np.load(path, allow_pickle=False)
    names = [str(s) for s in z["names"]]
    out = {nm: {k: z["f%d__%s" % (i, k)].astype(np.float64) for k in METRICS + ("nmse_k", "nmse_v") if "f%d__%s" % (i, k) in z.files}
           for i, nm in enumerate(names)}
    return json.loads(str(z["meta"])), out

def save_raw_visit(path, meta, results):
    names = list(results)
    arrs = {"names": np.array(names), "meta": np.array(json.dumps(meta))}
    for i, nm in enumerate(names):
        for k, a in results[nm].items():
            arrs["f%d__%s" % (i, k)] = np.asarray(a, dtype=F32)
    tmp = path + ".tmp.npz"
    np.savez(tmp, **arrs)
    os.replace(tmp, path)

def load_visit_arrays(dump, m, vi):
    v, n, nq = vi["visit"], m["n_pos"], len(m["qpos"])
    rd = lambda suffix, dt, shape: np.fromfile(os.path.join(dump, "visit%d_%s" % (v, suffix)), dtype=dt).reshape(shape)
    return dict(k=rd("k.f16", "<f2", (n, KVH, HD)), v=rd("v.f16", "<f2", (n, KVH, HD)), q=rd("q.f16", "<f2", (nq, HEADS, HD)),
                r=rd("r.f32", "<f4", (nq, HEADS, m["rel"])), sink=rd("sink.f32", "<f4", (nq, HEADS)),
                table=rd("table.f32", "<f4", (m["rel"], m["extent"])))

def peak_rss_gb():
    import resource
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / (1024.0 ** 3 if sys.platform == "darwin" else 1024.0 ** 2)

def run_shard(dump, rawdir, visits, names, chunk=4096, qchunk=8, regions=True, log=print):
    with open(os.path.join(dump, "manifest.json")) as fh:
        m = json.load(fh)
    os.makedirs(rawdir, exist_ok=True)
    for vi in m["visits"]:
        if visits is not None and vi["visit"] not in visits:
            continue
        v = vi["visit"]
        path = raw_path(rawdir, v)
        meta = dict(n_pos=m["n_pos"], extent=m["extent"], qpos=m["qpos"], visit=v, synthetic=bool(m.get("synthetic")), dump=os.path.basename(dump.rstrip("/")))
        have = load_raw_visit(path)[1] if os.path.exists(path) else {}
        todo = [x for x in names if x not in have]
        log("visit %d: %d formats to run (%d already in %s)" % (v, len(todo), len(have), path))
        if not todo:
            continue
        d = load_visit_arrays(dump, m, vi)
        t0 = time.time()
        for i in range(0, len(todo), 8):
            part = todo[i:i + 8]
            t1 = time.time()
            have.update(eval_visit(d, m, part, qchunk, chunk, regions))
            save_raw_visit(path, meta, have)
            log("visit %d: %d/%d formats done, last batch %.1f s, elapsed %.1f s, peak RSS %.2f GB" % (v, min(i + 8, len(todo)), len(todo), time.time() - t1, time.time() - t0, peak_rss_gb()))
        log("visit %d done in %.1f s" % (v, time.time() - t0))
    log("peak RSS %.2f GB" % peak_rss_gb())
# ---------------------------------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------------------------------
def _g(x):
    return "%.3e" % x

def _table(header, body):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    return "\n".join(out + ["| " + " | ".join(str(c) for c in row) + " |" for row in body]) + "\n"

def load_raw_dir(rawdir):
    per_visit, meta = {}, None
    for fn in sorted(os.listdir(rawdir)):
        mm = re.match(r"^visit(\d+)\.npz$", fn)
        if mm:
            meta, per_visit[int(mm.group(1))] = load_raw_visit(os.path.join(rawdir, fn))
    return meta, per_visit

def build_report(meta, per_visit, outdir):
    os.makedirs(outdir, exist_ok=True)
    visits = sorted(per_visit)
    fmts = [f for f in per_visit[visits[0]] if all(f in per_visit[v] for v in visits)]
    info = {f: EvalFmt(f) for f in fmts}
    cat = lambda f, met, ho=False: np.concatenate([(per_visit[v][f][met][1::2] if ho else per_visit[v][f][met]).ravel() for v in visits])
    reg = [r for r in ("first64", "near", "rest") if "rel_" + r in per_visit[visits[0]][fmts[0]]]
    rows = []
    def add(scope, visit, f, met, a):
        med, p95, mean = ne._stat(a)
        rows.append([scope, visit, f, met, "%.6g" % med, "%.6g" % p95, "%.6g" % mean])
    for f in fmts:
        for v in visits:
            for met in METRICS:
                if met in per_visit[v][f] and not met.startswith("rel_"):
                    add("visit", v, f, met, per_visit[v][f][met])
            add("visit", v, f, "nmse_k", per_visit[v][f]["nmse_k"]); add("visit", v, f, "nmse_v", per_visit[v][f]["nmse_v"])
        for met in METRICS:
            if met.startswith("rel_") and met[4:] not in reg:
                continue
            add("region" if met.startswith("rel_") else "all", "all", f, met, cat(f, met))
        add("all", "all", f, "nmse_k", np.concatenate([per_visit[v][f]["nmse_k"] for v in visits]))
        add("all", "all", f, "nmse_v", np.concatenate([per_visit[v][f]["nmse_v"] for v in visits]))
        for met in ("rel", "kl", "mae"):
            add("heldout", "all", f, met, cat(f, met, True))
    with open(os.path.join(outdir, "report.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["scope", "visit", "format", "metric", "median", "p95", "mean"])
        w.writerows(rows)
    st = {f: dict(rel=ne._stat(cat(f, "rel")), kl=ne._stat(cat(f, "kl")), hrel=ne._stat(cat(f, "rel", True)), hkl=ne._stat(cat(f, "kl", True)),
                  nk=float(np.median(np.concatenate([per_visit[v][f]["nmse_k"] for v in visits]))),
                  nv=float(np.median(np.concatenate([per_visit[v][f]["nmse_v"] for v in visits])))) for f in fmts}
    order = sorted(fmts, key=lambda f: (info[f].shipped_pos, st[f]["rel"][0]))
    pr = {order[i] for i in pareto_indices([(info[f].shipped_pos, st[f]["rel"][0]) for f in order])}
    pk = {order[i] for i in pareto_indices([(info[f].shipped_pos, st[f]["kl"][0]) for f in order])}
    md = ["# KV format sweep: offline report\n",
          "Dump: n_pos=%d, visits=%s, sampled query positions=%d%s. Reference is fp16 (the dump); the output gate is omitted; the sink and "
          "the relative bias are modelled. Statistics are median / p95 over sampled positions x 24 query heads (x visits). "
          "Bytes/position are summed over 8 kv heads x 8 visits: 'exact' from the layout (NVFP4 row = 64 B codes + 8 B scales = 72 B), "
          "'shipped' with the 8 B pad (80 B rows; legacy = 10240 B = 10 KiB). Fixed = centering means, codebooks and KIVI open buffers "
          "(context independent, not in the per-position figure); mirror rings are in their own table.\n"
          % (meta["n_pos"], visits, len(meta["qpos"]), " (SYNTHETIC data, not model output)" if meta.get("synthetic") else "")]
    md.append("## Summary (sorted by shipped bytes/position)\n")
    md.append("Pareto: R = non-dominated in (shipped bytes, rel err median), K = in (shipped bytes, KL median). 'held-out' columns score every "
              "format on the odd-indexed queries only; calib 'held-out' = calibrated on the even queries, 'in-sample' = @cal-all.\n")
    md.append(_table(["format", "B/pos exact", "B/pos shipped", "fixed B", "K NMSE", "V NMSE", "KL med", "KL p95", "rel med", "rel p95",
                      "held-out KL med", "held-out rel med", "calib", "Pareto"],
                     [[f, info[f].exact_pos, info[f].shipped_pos, info[f].fixed_bytes, _g(st[f]["nk"]), _g(st[f]["nv"]), _g(st[f]["kl"][0]),
                       _g(st[f]["kl"][1]), _g(st[f]["rel"][0]), _g(st[f]["rel"][1]), _g(st[f]["hkl"][0]), _g(st[f]["hrel"][0]), info[f].calib,
                       ("R" if f in pr else "") + ("K" if f in pk else "")] for f in order]))
    md.append("## Per visit: median relative output error\n")
    md.append(_table(["format"] + ["v%d" % v for v in visits], [[f] + [_g(np.median(per_visit[v][f]["rel"])) for v in visits] for f in order]))
    md.append("## Per visit: median KL\n")
    md.append(_table(["format"] + ["v%d" % v for v in visits], [[f] + [_g(np.median(per_visit[v][f]["kl"])) for v in visits] for f in order]))
    if reg:
        md.append("## Region breakdown: median relative output error (oracle substitution, fp16 outside the region)\n")
        md.append(_table(["format", "all keys"] + reg, [[f, _g(st[f]["rel"][0])] + [_g(np.median(cat(f, "rel_" + r))) for r in reg] for f in order]))
    md.append("## Pareto-optimal formats\n")
    md.append(_table(["format", "B/pos shipped", "rel med", "KL med", "front"],
                     [[f, info[f].shipped_pos, _g(st[f]["rel"][0]), _g(st[f]["kl"][0]), ("rel " if f in pr else "") + ("KL" if f in pk else "")]
                      for f in order if f in pr or f in pk]))
    recs = [f for f in order if info[f].rec]
    if recs:
        md.append("## Recent-key mirror: ring bytes\n"
                  "Ring = N x 128 x width (fp8 1 B, fp16 2 B) per kv head per visit for K (x2 with kv), summed over 64 head-visits; amortized = ring / context length.\n")
        md.append(_table(["format", "ring B", "amortized B/pos @32K", "amortized B/pos @256K", "total B/pos @32K", "total B/pos @256K", "rel med", "KL med"],
                         [[f, info[f].ring_bytes, "%.1f" % info[f].amortized_ring(32768), "%.1f" % info[f].amortized_ring(262144),
                           "%.1f" % (info[f].shipped_pos + info[f].amortized_ring(32768)), "%.1f" % (info[f].shipped_pos + info[f].amortized_ring(262144)),
                           _g(st[f]["rel"][0]), _g(st[f]["kl"][0])] for f in recs]))
    held = [f for f in order if info[f].calib != "-" or f in ("legacy/legacy|r128", "mse/mse|r128", "f6/f6|r128")]
    if held:
        md.append("## Held-out comparison (odd-indexed queries; baselines scored on the same set)\n")
        md.append(_table(["format", "calib", "held-out rel med", "held-out KL med", "all-query rel med", "all-query KL med"],
                         [[f, info[f].calib, _g(st[f]["hrel"][0]), _g(st[f]["hkl"][0]), _g(st[f]["rel"][0]), _g(st[f]["kl"][0])] for f in held]))
    mixed = []
    for base, hi in (("legacy/legacy|r128", "fp8/legacy|r0"), ("f6/f6|r128", "fp8/f6|r0")):
        if all(x in per_visit[v] for v in visits for x in (base, hi)):
            mixed.append(mixed_proxy(per_visit, base, hi))
    if mixed:
        md.append("## Mixed precision per visit (fp8-K vs base K; V stays NVFP4 as in k8v4)\n"
                  "Visits are evaluated independently, so the proxy is additive (sum over visits of each visit's median over queries x heads) "
                  "and cannot see propagation between visits. Assignment string: one letter per visit 0..%d, F = fp8 K, n = base K.\n" % (len(visits) - 1))
        with open(os.path.join(outdir, "mixed.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["base", "hi", "assign", "n_fp8k", "rel_sum", "kl_sum", "bytes_exact", "bytes_shipped", "pareto_rel", "pareto_kl"])
            for mx in mixed:
                for r in mx["table"]:
                    w.writerow([mx["base"], mx["hi"], r["assign"], r["n_fp8k"], "%.6g" % r["rel_sum"], "%.6g" % r["kl_sum"], r["exact"], r["shipped"], r["pareto_rel"], r["pareto_kl"]])
        for mx in mixed:
            md.append("### base %s, hi %s\n" % (mx["base"], mx["hi"]))
            md.append("Promote one visit to fp8-K (delta vs base for that visit):\n")
            md.append(_table(["visit", "d rel med", "d KL med", "+B/pos exact", "+B/pos shipped"],
                             [[p["visit"], "%+.3e" % p["d_rel"], "%+.3e" % p["d_kl"], p["d_exact"], p["d_shipped"]] for p in mx["promote"]]))
            md.append("Pareto front over all %d assignments (full sorted table in mixed.csv):\n" % len(mx["table"]))
            md.append(_table(["assign", "B/pos exact", "B/pos shipped", "sum rel med", "sum KL med", "front"],
                             [[r["assign"], r["exact"], r["shipped"], _g(r["rel_sum"]), _g(r["kl_sum"]), ("rel " if r["pareto_rel"] else "") + ("KL" if r["pareto_kl"] else "")]
                              for r in mx["table"] if r["pareto_rel"] or r["pareto_kl"]]))
    with open(os.path.join(outdir, "report.md"), "w") as fh:
        fh.write("\n".join(md))
    return mixed
# ---------------------------------------------------------------------------------------------------------------------
# Selftest
# ---------------------------------------------------------------------------------------------------------------------
_failed = []
def check(name, ok, detail=""):
    print("%s: %s%s" % (name, "PASS" if ok else "FAIL", (" (" + detail + ")") if detail and not ok else ""))
    if not ok:
        _failed.append(name)

def selftest():
    rng = np.random.default_rng(11)
    with tempfile.TemporaryDirectory() as td:
        ext = 64
        m, arrs = ne.write_synthetic_dump(td, n_pos=300, n_visits=8, n_q=16, extent=ext)
        _, vis = ne.read_dump(td)
        d0, qp = vis[0], np.asarray(m["qpos"])
        ev = lambda names, d=d0, **kw: eval_visit(d, m, names, **kw)
        fm = ["fp16/fp16|r0", "fp8/fp8|r0", "legacy/legacy|r128", "fp8/legacy|r128", "fp16/legacy|r128", "fp16/fp16|r128"]
        base = ev(fm + ["legacy/legacy|r128+rec1000000f8", "legacy/legacy|r128+rec0f8", "legacy/legacy|r128+rec1000000f16",
                        "legacy/legacy|r128+rec1000000f16kv", "g128b4s/fp16|r0", "g32b4s/fp16|r0"], qchunk=5)
        z = base["fp16/fp16|r0"]
        check("fp16 gives zero error", all(float(np.abs(z[k]).max()) == 0.0 for k in ("rel", "kl", "mae", "nmse_k", "nmse_v", "rel_first64", "rel_near", "rel_rest")))
        # cross-check against ne.eval_arrays
        ref = ne.eval_arrays(d0["k"], d0["v"], d0["q"], d0["r"], d0["sink"], d0["table"], qp, ["legacy"], extent=ext, chunk=64, qchunk=3)["legacy"]
        mine = base["legacy/legacy|r128"]
        dif = {k: float(np.abs(mine[k] - ref[k]).max() / max(np.abs(ref[k]).max(), 1e-30)) for k in ("rel", "kl", "mae", "rel_first64", "rel_near", "rel_rest", "nmse_k", "nmse_v")}
        check("eval_visit legacy matches ne.eval_arrays (rel, kl, mae, regions, nmse) to 1e-5", max(dif.values()) < 1e-5, str(dif))
        # sink matters / centering restored
        L = rng.standard_normal((1, HEADS, 40)).astype(F32)
        sk = rng.standard_normal((1, HEADS)).astype(F32)
        v = rng.standard_normal((40, KVH, HD)).astype(F32)
        o1 = ne._out(ne._softmax_parts(L, sk)[0], v)
        o2 = ne._out(ne._softmax_parts(L + F32(3), sk)[0], v)
        o3 = ne._out(ne._softmax_parts(L + F32(3), sk + F32(3))[0], v)
        check("sink matters: a constant logit offset changes the output when the sink is finite", float(ne._relerr(o2, o1.astype(np.float64)).min()) > 1e-3
              and float(ne._relerr(o3, o1.astype(np.float64)).max()) < 1e-5)
        cen = ev(["fp16+ctr/fp16|r0", "fp16+ctr/fp16|r128", "fp16/fp16|r128"])
        c0, c1, cr = cen["fp16+ctr/fp16|r0"], cen["fp16+ctr/fp16|r128"], cen["fp16/fp16|r128"]
        # r0: exactly zero. r128: the rotation round trip alone leaves ~1e-6 (fp16/fp16|r128), centering must not add to it.
        check("centering restored: Centered(identity) gives rel error 0 and KL 0 (r0 exact; r128 equal to the uncentered rotated fp16 floor)",
              float(c0["rel"].max()) < 1e-6 and float(np.abs(c0["kl"]).max()) < 1e-10 and float(c1["rel"].max()) <= 2 * float(cr["rel"].max()) + 1e-7
              and float(np.abs(c1["kl"]).max()) <= 2 * float(np.abs(cr["kl"]).max()) + 1e-9,
              str({k: (float(c["rel"].max()), float(np.abs(c["kl"]).max())) for k, c in cen.items()}))
        # recent mirror / KIVI open group
        same = lambda a, b: all(np.allclose(a[k], b[k], atol=1e-9, rtol=1e-7) for k in ("rel", "kl", "mae"))
        check("recent mirror with N >= every distance equals the hi format (fp8-K)", same(base["legacy/legacy|r128+rec1000000f8"], base["fp8/legacy|r128"]))
        check("recent mirror N=0 equals the base", same(base["legacy/legacy|r128+rec0f8"], base["legacy/legacy|r128"]))
        check("recent mirror fp16 N >= every distance equals fp16-K", same(base["legacy/legacy|r128+rec1000000f16"], base["fp16/legacy|r128"]))
        check("recent mirror kv fp16 N >= every distance equals fp16 K+V", same(base["legacy/legacy|r128+rec1000000f16kv"], base["fp16/fp16|r128"]))
        mk = tail_mask(EvalFmt("g32b4s/fp16|r0"), [70, 63, 64], 100)
        check("KIVI open group mask: j >= (p//G)*G (and j <= p)", bool(mk[0].tolist() == [j >= 64 and j <= 70 for j in range(100)]
              and mk[1].tolist() == [j <= 63 and j >= 32 for j in range(100)] and mk[2].tolist() == [j == 64 for j in range(100)]))
        g = base["g128b4s/fp16|r0"]["rel"]
        lo, hi_ = qp < 128, qp >= 128
        check("KIVI open group uses fp16: no error while the whole context is the open group (p<128), error after sealing",
              bool(lo.any() and hi_.any() and np.abs(g[lo]).max() < 1e-6 and g[hi_].min() > 0), "lo %s hi %s" % (lo.sum(), hi_.sum()))
        # held-out split
        for n_q in (1, 2, 7, 16, 63):
            a, b = kq.cal_indices(n_q, "even"), kq.heldout_indices(n_q, "even")
            if not (set(a) & set(b) == set() and sorted(set(a) | set(b)) == list(range(n_q))):
                check("held-out split disjoint and complete", False, "n_q %d" % n_q)
                break
        else:
            check("held-out split disjoint and complete", True)
        # bytes
        fb = {n: EvalFmt(n) for n in ("legacy/legacy|r128", "fp8/fp8|r0", "fp16/fp16|r0", "fp8/legacy|r0")}
        check("bytes/position: legacy 10240 shipped (9216 exact), fp8 16384, fp16 32768, k8v4 13312",
              (fb["legacy/legacy|r128"].shipped_pos, fb["legacy/legacy|r128"].exact_pos, fb["fp8/fp8|r0"].shipped_pos, fb["fp16/fp16|r0"].shipped_pos,
               fb["fp8/legacy|r0"].shipped_pos) == (10240, 9216, 16384, 32768, 13312),
              str([(k, v.shipped_pos, v.exact_pos) for k, v in fb.items()]))
        # raw shard roundtrip + 8 visits for mixed
        raw = os.path.join(td, "raw")
        run_shard(td, raw, None, ["legacy/legacy|r128", "fp8/legacy|r0", "fp8/fp8|r0", "fp16/fp16|r0"], chunk=128, regions=True, log=lambda s: None)
        meta, per_visit = load_raw_dir(raw)
        check("raw shards: 8 visits written, roundtrip equals direct evaluation (float32)", len(per_visit) == 8 and np.allclose(
            per_visit[0]["legacy/legacy|r128"]["rel"], base["legacy/legacy|r128"]["rel"], rtol=1e-5, atol=1e-7))
        mx = mixed_proxy(per_visit, "legacy/legacy|r128", "fp8/legacy|r0")
        t = {r["assign"]: r for r in mx["table"]}
        med = lambda f, k: sum(float(np.median(per_visit[v][f][k])) for v in per_visit)
        check("mixed proxy: 256 assignments, all-base = sum of base visits, all-fp8K = sum of k8v4 visits",
              len(mx["table"]) == 256 and len(t) == 256 and abs(t["n" * 8]["rel_sum"] - med("legacy/legacy|r128", "rel")) < 1e-12
              and abs(t["F" * 8]["rel_sum"] - med("fp8/legacy|r0", "rel")) < 1e-12 and abs(t["F" * 8]["kl_sum"] - med("fp8/legacy|r0", "kl")) < 1e-15
              and t["n" * 8]["shipped"] == 10240 and t["F" * 8]["shipped"] == 13312)
        ok = True
        for key, flag in (("rel_sum", "pareto_rel"), ("kl_sum", "pareto_kl")):
            front = [r for r in mx["table"] if r[flag]]
            for r in front:
                ok &= not any(o["shipped"] <= r["shipped"] and o[key] <= r[key] and (o["shipped"] < r["shipped"] or o[key] < r[key]) for o in mx["table"])
            ok &= len(front) >= 2
        check("mixed proxy Pareto front is non-dominated", bool(ok))
        out = os.path.join(td, "rep")
        build_report(meta, per_visit, out)
        txt = open(os.path.join(out, "report.md")).read()
        cs = open(os.path.join(out, "report.csv")).read().splitlines()
        check("report writer produces md and csv (10240 and 16384 B/position present, scopes visit/all/heldout/region)",
              "| legacy/legacy|r128 | 9216 | 10240 |" in txt and "| fp8/fp8|r0 | 16384 | 16384 |" in txt and os.path.exists(os.path.join(out, "mixed.csv"))
              and {"visit", "all", "heldout", "region"} <= {ln.split(",")[0] for ln in cs[1:]})
    ne_sets = stage1_formats()
    check("stage1 set: names parse, unique, include legacy/mse/f6/fp8/k8v4 and the recent mirrors", len({EvalFmt(n).name for n in ne_sets}) == len(ne_sets) >= 170
          and "fp8/legacy|r0" in ne_sets and any("+rec" in n for n in ne_sets))
    check("stage2 set from a shortlist", len(stage2_formats(["g32b4s", "g64b5a/fp16|r0"])) == 8)
    print("selftest: %s" % ("FAILED: " + ", ".join(_failed) if _failed else "all checks PASS"))
    return 1 if _failed else 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump"); ap.add_argument("--raw"); ap.add_argument("--out")
    ap.add_argument("--visits", help="comma list of visit ids (default all)")
    ap.add_argument("--formats", help="comma list of format names (explicit lists are used as given)")
    ap.add_argument("--set", dest="fset", choices=("stage1", "stage2"))
    ap.add_argument("--kivi-shortlist", default="", help="comma list of K-only KIVI names for stage2 (e.g. g32b4s or g32b4s/fp16|r0)")
    ap.add_argument("--heldout", action="store_true", help="include the @cal-even (calibrate even queries, score odd) formats of a named set")
    ap.add_argument("--no-regions", action="store_true", help="skip the region oracle substitution (3 extra softmaxes per format)")
    ap.add_argument("--chunk", type=int, default=4096); ap.add_argument("--qchunk", type=int, default=8)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--list-set", choices=("stage1", "stage2"))
    ap.add_argument("--synthetic-dump", metavar="DIR"); ap.add_argument("--synthetic-n-pos", type=int, default=300)
    ap.add_argument("--synthetic-n-visits", type=int, default=2)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.synthetic_dump:
        mm, _ = ne.write_synthetic_dump(a.synthetic_dump, n_pos=a.synthetic_n_pos, n_visits=a.synthetic_n_visits)
        print("wrote synthetic dump to %s (%d B, n_pos=%d, visits=%d)" % (a.synthetic_dump, ne.dump_size(mm), mm["n_pos"], mm["n_visits"]))
        return 0
    sl = [x for x in a.kivi_shortlist.split(",") if x]
    if a.list_set:
        print("\n".join(named_set(a.list_set, sl, a.heldout)))
        return 0
    if a.report:
        if not a.raw or not a.out:
            ap.error("--report needs --raw and --out")
        meta, pv = load_raw_dir(a.raw)
        build_report(meta, pv, a.out)
        print("wrote", os.path.join(a.out, "report.md"), "and report.csv")
        return 0
    if not (a.dump and a.raw and (a.formats or a.fset)):
        ap.error("--dump, --raw and --formats|--set are required (or --report / --selftest / --synthetic-dump)")
    names = a.formats.split(",") if a.formats else named_set(a.fset, sl, a.heldout)
    run_shard(a.dump, a.raw, [int(x) for x in a.visits.split(",")] if a.visits else None, names, a.chunk, a.qchunk, not a.no_regions,
              log=lambda s: print(s, flush=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
