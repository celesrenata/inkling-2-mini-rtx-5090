#!/usr/bin/env python3
"""Offline NVFP4 K/V accuracy evaluation for Inkling 2 Mini (CPU only, numpy, no CUDA, no GPU).

Reads a K/V/Q dump (format below), applies each candidate quantizer and reports reconstruction error and attention-output
error per visit and per KV/query head, against fp16 (the dump), the fp8 format and the legacy NVFP4 format.

Run:   nvfp4_eval.py --dump DIR --out OUTDIR [--formats a,b,c] [--visits 0,1]
       nvfp4_eval.py --synthetic-dump DIR [--synthetic-n-pos 300]
       nvfp4_eval.py --selftest
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

F32 = np.float32
HEAD_DIM = 128
KV_HEADS = 8
HEADS = 24
GROUP = HEADS // KV_HEADS
REL = 16
EXTENT = 1024
FIRST_KEYS = 64
SCALE_FLOOR_DIV6 = F32(6.0 * 2.0 ** -9)
SCALE_FLOOR_DIV4 = F32(4.0 * 2.0 ** -9)
INV_SQRT_128 = F32(0.08838834764831845)

EPILOG = """
DUMP FORMAT (written by the GPU patch 0010, read here). A directory with manifest.json
  {n_pos, n_visits=8, kv_heads=8, head_dim=128, heads=24, rel=16, extent=1024, scale, qk_clip, rel_clip, log_floor,
   log_alpha, qpos:[<=64 ints], visits:[{visit, layer, full:true}]}
and, per visit v (all little-endian, row-major):
  visit{v}_k.f16     fp16 [n_pos][8][128]   the value store_kv_nvfp4 receives (val*f), before the key rotation
  visit{v}_v.f16     fp16 [n_pos][8][128]
  visit{v}_q.f16     fp16 [n_q][24][128]    clipped and tau-scaled, NOT rotated
  visit{v}_r.f32     fp32 [n_q][24][16]     relative state, clipped and tau-scaled
  visit{v}_sink.f32  fp32 [n_q][24]
  visit{v}_table.f32 fp32 [16][1024]
For n_pos=32768, n_q=64, 8 visits the dump is 1,078,247,680 B (about 1.00 GiB): K+V 1,073,741,824 + Q 3,145,728 + r 786,432
+ sink 49,152 + table 524,288 + qpos 256. fp16 storage adds <= 2^-11 relative error, three orders below the NVFP4 error.

ATTENTION MODEL. For query head h (kv head h//3) at sampled position p:
  logit_j = (1/sqrt(128)) q.k_j + (p-j < 1024 ? sum_d r[d]*table[d][p-j] : 0)    for keys j <= p
  softmax over the keys j<=p AND the per-head sink logit (the sink only enters the denominator), o = sum_j p_j v_j.
q and r already carry qk_clip/rel_clip and the log-scale tau. OMITTED: the output gate (elementwise sigmoid); it scales the
reference and the tested output identically. Q is not rotated in the dump: the tool applies the rotation of the format
under test to q and k together (rot(q).rot(k) = q.k up to float error). The fp16 format is the reference.

FORMATS: base[+krot][+vrot]. bases: fp16 (exact), fp8 (unit-scale E4M3 per element, 128 B), legacy (amax/6 -> E4M3, 80 B),
mse (best of 6 scale codes c0, c0-1, c0+1, c4, c4-1, c4+1 by block SSE), f6 (best of c0, c4: Four Over Six), fp16scale
(fp16 block scale, evaluation only), sidecar4 (4 largest |x| per row kept as FP8, evaluation only), k8v4 (K fp8, V legacy).
krot: r128 (default, today), r16, r0. vrot: v0 (default, today), v128, v16 (evaluation only).

METRICS. K/V NMSE per (visit, kv head) in the stored domain (K rotated). Per (visit, query head, sampled position):
relative output error ||o-o_ref||/||o_ref||, mean absolute logit error, KL(p_ref||p) over keys+sink; medians and p95 over
positions. Region breakdown by oracle substitution: the format is applied only to keys (and their values) in the region,
fp16 elsewhere; regions: first 64 positions, near (the last 1024 positions before the query, excluding the first 64), rest.
Outputs OUTDIR/report.md and OUTDIR/report.csv.
"""

# ---------------------------------------------------------------------------------------------------------------------
# E4M3 / E2M1
# ---------------------------------------------------------------------------------------------------------------------


def _e4m3_decode_code(c):
    e, m = c >> 3, c & 7
    if e == 0:
        return m * 2.0 ** -9
    return (1.0 + m / 8.0) * 2.0 ** (e - 7)


E4_VALS = np.array([_e4m3_decode_code(c) for c in range(127)], dtype=np.float64)  # codes 0..126; 0x7f is NaN
E4_VALS32 = E4_VALS.astype(F32)
E4_MIDS = (E4_VALS[:-1] + E4_VALS[1:]) / 2.0
E2M1_MAG = np.array([0, 0.5, 1, 1.5, 2, 3, 4, 6], dtype=F32)


def e4m3_encode_mag(a):
    """Nearest E4M3 code of magnitudes a >= 0, ties to the even code, saturating at 448 (code 126)."""
    a = np.asarray(a, dtype=np.float64)
    c = np.searchsorted(E4_MIDS, a, side="left")
    tie = (c < len(E4_MIDS)) & (E4_MIDS[np.minimum(c, len(E4_MIDS) - 1)] == a) & ((c & 1) == 1)
    return np.where(tie, c + 1, c).astype(np.int64)


def fp8_roundtrip(x):
    """Unit-scale E4M3 per element (store_kv `__nv_fp8_e4m3(v)`), returned as float32."""
    x = np.asarray(x, dtype=F32)
    return (np.sign(x) * E4_VALS32[e4m3_encode_mag(np.abs(x))]).astype(F32)


def e2m1_code(v):
    """E2M1 code (magnitude 0..7, bit 3 = sign), thresholds as kv_fp4.cuh:22-34."""
    a = np.abs(v)
    m = ((a > 0.25).astype(np.uint8) + (a >= 0.75) + (a > 1.25) + (a >= 1.75) + (a > 2.5) + (a >= 3.5) + (a > 5.0))
    return (m | (np.signbit(v).astype(np.uint8) << 3)).astype(np.uint8)


def e2m1_value(c):
    mag = E2M1_MAG[c & 7]
    return np.where(c & 8, -mag, mag).astype(F32)


# ---------------------------------------------------------------------------------------------------------------------
# Walsh-Hadamard transforms (same butterfly order as hadamard128_warp: channel distance 1, 2, then 4 .. 64)
# ---------------------------------------------------------------------------------------------------------------------


def _wht(x, n, scale):
    x = np.array(x, dtype=F32, copy=True)
    lead = x.shape[:-1]
    d = 1
    while d < n:
        y = x.reshape(lead + (-1, 2, d))
        lo, hi = y[..., 0, :].copy(), y[..., 1, :].copy()
        y[..., 0, :] = lo + hi
        y[..., 1, :] = lo - hi
        x = y.reshape(lead + (-1,))
        d *= 2
    return (x * scale).astype(F32)


def wht128(x):
    assert x.shape[-1] == HEAD_DIM
    return _wht(x, 128, INV_SQRT_128)


def wht16(x):
    assert x.shape[-1] == HEAD_DIM
    lead = x.shape[:-1]
    return _wht(x.reshape(lead + (HEAD_DIM // 16, 16)), 16, F32(0.25)).reshape(lead + (HEAD_DIM,))


def rotate(x, kind):
    if kind in ("r0", "v0"):
        return np.asarray(x, dtype=F32)
    if kind in ("r128", "v128"):
        return wht128(x)
    if kind in ("r16", "v16"):
        return wht16(x)
    raise ValueError("unknown rotation " + kind)


# ---------------------------------------------------------------------------------------------------------------------
# Block quantizers on float32 [N,16]
# ---------------------------------------------------------------------------------------------------------------------


def _codes_for(xb, s):
    t = np.minimum(np.maximum(xb / s[:, None], F32(-6)), F32(6)).astype(F32)
    return e2m1_code(t)


def _block_amax(xb):
    return np.abs(xb).max(axis=1)


def legacy_blocks(xb):
    """The shipped writer: scale code = e4m3(max(amax, 6*2^-9)/6), codes by the spec rounding."""
    xb = xb.astype(F32)
    sc = e4m3_encode_mag(np.maximum(_block_amax(xb), SCALE_FLOOR_DIV6) / F32(6))
    s = E4_VALS32[sc]
    codes = _codes_for(xb, s)
    return (e2m1_value(codes) * s[:, None]).astype(F32), codes, sc.astype(np.uint8)


def _fma_acc(p, d):
    """p = fma(d, d, p) in float32; the exact product is formed in float64 (rounds twice in rare cases)."""
    return (d.astype(np.float64) * d.astype(np.float64) + p.astype(np.float64)).astype(F32)


def block_sse(xb, dq):
    """sum (v-dq)^2 as ((p0+p1)+(p2+p3)), p_i the fma running sum of quad i in channel order."""
    d = (xb - dq).astype(F32).reshape(-1, 4, 4)
    p = np.zeros((d.shape[0], 4), dtype=F32)
    for i in range(4):
        p = _fma_acc(p, d[:, :, i])
    return ((p[:, 0] + p[:, 1]) + (p[:, 2] + p[:, 3])).astype(F32)


def search_blocks(xb, mode):
    """mode 'mse': candidates c0, c0-1, c0+1, c4, c4-1, c4+1; 'f6': c0, c4. Smallest SSE, earliest wins ties (c0 first)."""
    xb = xb.astype(F32)
    amax = _block_amax(xb)
    c0 = e4m3_encode_mag(np.maximum(amax, SCALE_FLOOR_DIV6) / F32(6))
    c4 = e4m3_encode_mag(np.maximum(amax, SCALE_FLOOR_DIV4) / F32(4))
    if mode == "mse":
        cand = [c0, c0 - 1, c0 + 1, c4, c4 - 1, c4 + 1]
    else:
        cand = [c0, c4]
    cand = [np.clip(c, 1, 126) for c in cand]
    best_sse = best_dq = best_codes = best_sc = None
    for k, c in enumerate(cand):
        valid = np.ones(len(c), dtype=bool)
        for e in cand[:k]:
            valid &= c != e
        s = E4_VALS32[c]
        codes = _codes_for(xb, s)
        dq = (e2m1_value(codes) * s[:, None]).astype(F32)
        sse = block_sse(xb, dq)
        if best_sse is None:
            best_sse, best_dq, best_codes, best_sc = sse, dq, codes, c.copy()
            continue
        take = valid & (sse < best_sse)
        best_sse = np.where(take, sse, best_sse)
        best_dq = np.where(take[:, None], dq, best_dq)
        best_codes = np.where(take[:, None], codes, best_codes)
        best_sc = np.where(take, c, best_sc)
    return best_dq, best_codes, best_sc.astype(np.uint8)


def fp16scale_blocks(xb):
    xb = xb.astype(F32)
    s = (_block_amax(xb) / F32(6)).astype(np.float16).astype(F32)
    s = np.where(s == 0, F32(1), s).astype(F32)
    codes = _codes_for(xb, s)
    return (e2m1_value(codes) * s[:, None]).astype(F32), codes, None


def quantize_blocks(base, xb):
    """float32 [N,16] -> (dq [N,16], codes [N,16] or None, scale codes [N] or None)."""
    if base == "legacy":
        return legacy_blocks(xb)
    if base in ("mse", "f6"):
        return search_blocks(xb, base)
    if base == "fp16scale":
        return fp16scale_blocks(xb)
    raise ValueError("unknown block quantizer " + base)


def quantize_rows(base, x):
    """float32 [..., 128] (already in the stored domain) -> dequantized float32, same shape."""
    x = np.asarray(x, dtype=F32)
    if base == "fp16":
        return x
    if base == "fp8":
        return fp8_roundtrip(x)
    shape = x.shape
    if base == "sidecar4":
        rows = x.reshape(-1, HEAD_DIM)
        idx = np.argpartition(-np.abs(rows), 3, axis=1)[:, :4]
        side = np.zeros(rows.shape, dtype=bool)
        np.put_along_axis(side, idx, True, axis=1)
        rest = np.where(side, F32(0), rows)
        dq = quantize_blocks("legacy", rest.reshape(-1, 16))[0].reshape(rows.shape)
        return np.where(side, fp8_roundtrip(rows), dq).astype(F32).reshape(shape)
    return quantize_blocks(base, x.reshape(-1, 16))[0].reshape(shape)


# ---------------------------------------------------------------------------------------------------------------------
# Format registry
# ---------------------------------------------------------------------------------------------------------------------

BLOCK_BASES = ("legacy", "mse", "f6", "fp16scale", "sidecar4")


class Fmt:
    def __init__(self, name):
        self.name = name
        parts = name.split("+")
        base = parts[0]
        self.krot, self.vrot = "r128", "v0"
        for p in parts[1:]:
            if p.startswith("r"):
                self.krot = p
            elif p.startswith("v"):
                self.vrot = p
            else:
                raise ValueError("bad format " + name)
        if base == "k8v4":
            self.kbase, self.vbase = "fp8", "legacy"
            self.row_bytes = 128 + 80
        elif base in ("fp16", "fp8"):
            self.kbase = self.vbase = base
            self.krot, self.vrot = "r0", "v0"
            self.row_bytes = 256 if base == "fp16" else 128
        elif base in BLOCK_BASES:
            self.kbase = self.vbase = base
            self.row_bytes = 80
        else:
            raise ValueError("unknown format base " + base)
        if base == "k8v4":
            self.krot = "r0"
        # K+V bytes per kv-head position pair, for capacity
        self.kv_bytes = (self.row_bytes if base != "k8v4" else 128) + (self.row_bytes if base != "k8v4" else 80)
        if base == "fp16":
            self.kv_bytes = 512

    def quant_k(self, x):
        xr = rotate(x, self.krot)
        return xr, quantize_rows(self.kbase, xr)

    def quant_v(self, x):
        xr = rotate(x, self.vrot)
        return xr, quantize_rows(self.vbase, xr)


DEFAULT_FORMATS = ["fp16", "fp8", "legacy", "mse", "f6", "fp16scale", "sidecar4", "legacy+r16", "legacy+r0",
                   "mse+r16", "legacy+v128", "legacy+v16", "k8v4"]
REFS = ["fp16", "fp8", "legacy"]


# ---------------------------------------------------------------------------------------------------------------------
# Dump reading / writing
# ---------------------------------------------------------------------------------------------------------------------


def dump_size(m):
    """Bytes of the whole dump (manifest.json excluded; qpos is 4 B per sampled position inside the manifest)."""
    nv, n, nq = m["n_visits"], m["n_pos"], len(m["qpos"])
    kvh, hd, hh, rel, ext = m["kv_heads"], m["head_dim"], m["heads"], m["rel"], m["extent"]
    per = (2 * n * kvh * hd * 2) + (nq * hh * hd * 2) + (nq * hh * rel * 4) + (nq * hh * 4) + (rel * ext * 4)
    return nv * per + 4 * nq


def read_dump(path):
    with open(os.path.join(path, "manifest.json")) as f:
        m = json.load(f)
    n, nq = m["n_pos"], len(m["qpos"])
    visits = []
    for vi in m["visits"]:
        v = vi["visit"]

        def rd(suffix, dtype, shape):
            return np.fromfile(os.path.join(path, "visit%d_%s" % (v, suffix)), dtype=dtype).reshape(shape)

        visits.append(dict(
            info=vi,
            k=rd("k.f16", "<f2", (n, m["kv_heads"], m["head_dim"])),
            v=rd("v.f16", "<f2", (n, m["kv_heads"], m["head_dim"])),
            q=rd("q.f16", "<f2", (nq, m["heads"], m["head_dim"])),
            r=rd("r.f32", "<f4", (nq, m["heads"], m["rel"])),
            sink=rd("sink.f32", "<f4", (nq, m["heads"])),
            table=rd("table.f32", "<f4", (m["rel"], m["extent"])),
        ))
    return m, visits


def synthetic_visit(rng, n_pos, n_q, extent, rel=REL, heavy=True):
    """Random K/V/Q resembling the model: key rows with norm <= 16 sqrt 2, value rows rms 1, clipped queries."""
    def heavy_noise(shape):
        g = rng.standard_normal(shape)
        t = rng.standard_t(3, shape) / np.sqrt(3.0)
        return np.where(rng.random(shape) < 0.5, g, t) if heavy else g

    k = heavy_noise((n_pos, KV_HEADS, HEAD_DIM))
    k *= (16 * np.sqrt(2) * rng.uniform(0.3, 1.0, (n_pos, KV_HEADS, 1))) / np.sqrt((k ** 2).sum(-1, keepdims=True))
    v = heavy_noise((n_pos, KV_HEADS, HEAD_DIM))
    v /= np.sqrt((v ** 2).mean(-1, keepdims=True))
    q = rng.standard_normal((n_q, HEADS, HEAD_DIM))
    q *= 3.0 / np.sqrt((q ** 2).mean(-1, keepdims=True)) * 0.5
    return dict(
        k=k.astype("<f2"), v=v.astype("<f2"), q=q.astype("<f2"),
        r=(0.3 * rng.standard_normal((n_q, HEADS, rel))).astype("<f4"),
        sink=(rng.standard_normal((n_q, HEADS)) * 0.5).astype("<f4"),
        table=(0.5 * rng.standard_normal((rel, extent))).astype("<f4"))


def write_dump(path, m, visit_arrays):
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "manifest.json"), "w") as f:
        json.dump(m, f, indent=1)
    for vi, d in zip(m["visits"], visit_arrays):
        v = vi["visit"]
        for suffix, key, dt in (("k.f16", "k", "<f2"), ("v.f16", "v", "<f2"), ("q.f16", "q", "<f2"),
                                ("r.f32", "r", "<f4"), ("sink.f32", "sink", "<f4"), ("table.f32", "table", "<f4")):
            np.ascontiguousarray(d[key], dtype=dt).tofile(os.path.join(path, "visit%d_%s" % (v, suffix)))


def write_synthetic_dump(path, n_pos=300, n_visits=2, n_q=16, extent=EXTENT, seed=1234):
    rng = np.random.default_rng(seed)
    qpos = sorted(int(x) for x in rng.choice(np.arange(8, n_pos), size=min(n_q, n_pos - 8), replace=False))
    m = dict(n_pos=n_pos, n_visits=n_visits, kv_heads=KV_HEADS, head_dim=HEAD_DIM, heads=HEADS, rel=REL, extent=extent,
             scale=float(INV_SQRT_128), qk_clip=16 * 2 ** 0.5, rel_clip=8.0, log_floor=8192.0, log_alpha=0.1,
             qpos=qpos, synthetic=True, visits=[dict(visit=i, layer=i, full=True) for i in range(n_visits)])
    arrs = [synthetic_visit(rng, n_pos, len(qpos), extent) for _ in range(n_visits)]
    write_dump(path, m, arrs)
    return m, arrs


# ---------------------------------------------------------------------------------------------------------------------
# Attention evaluation
# ---------------------------------------------------------------------------------------------------------------------


def standard_regions():
    return {
        "first64": lambda valid, dist, j: valid & (j < FIRST_KEYS),
        "near": lambda valid, dist, j: valid & (j >= FIRST_KEYS) & (dist < EXTENT_HOLDER[0]),
        "rest": lambda valid, dist, j: valid & (j >= FIRST_KEYS) & (dist >= EXTENT_HOLDER[0]),
    }


EXTENT_HOLDER = [EXTENT]


def _bias_dense(r, table, qpos, n_pos, extent):
    """[n_q, 24, n_pos] relative bias, zero outside the near range."""
    bias = np.zeros((r.shape[0], r.shape[1], n_pos), dtype=F32)
    nb = np.einsum("qhd,dk->qhk", r.astype(F32), table.astype(F32))
    for i, p in enumerate(qpos):
        lo = max(0, p - extent + 1)
        js = np.arange(lo, p + 1)
        bias[i, :, lo:p + 1] = nb[i][:, p - js]
    return bias


def _quant_all(fmt, k, v, chunk):
    """Quantize the whole K and V; returns (dqk stored domain, dqv original domain, nmse_k[8], nmse_v[8])."""
    n = k.shape[0]
    dqk = np.empty((n, KV_HEADS, HEAD_DIM), dtype=F32)
    dqv = np.empty_like(dqk)
    ek = np.zeros(KV_HEADS); sk = np.zeros(KV_HEADS); ev = np.zeros(KV_HEADS); sv = np.zeros(KV_HEADS)
    for a in range(0, n, chunk):
        b = min(n, a + chunk)
        xr, dq = fmt.quant_k(k[a:b].astype(F32))
        dqk[a:b] = dq
        ek += ((dq.astype(np.float64) - xr) ** 2).sum(axis=(0, 2)); sk += (xr.astype(np.float64) ** 2).sum(axis=(0, 2))
        xr, dq = fmt.quant_v(v[a:b].astype(F32))
        ev += ((dq.astype(np.float64) - xr) ** 2).sum(axis=(0, 2)); sv += (xr.astype(np.float64) ** 2).sum(axis=(0, 2))
        dqv[a:b] = rotate(dq, fmt.vrot)
    return dqk, dqv, ek / np.maximum(sk, 1e-30), ev / np.maximum(sv, 1e-30)


def _softmax_parts(L, sink):
    """L [qc,24,n] with -inf at invalid keys. Returns p [qc,24,n] (float32), p_sink, logZ."""
    m = np.maximum(L.max(axis=-1), sink)
    e = np.exp(L - m[..., None])
    den = e.sum(axis=-1, dtype=np.float64) + np.exp((sink - m).astype(np.float64))
    return (e / den[..., None]).astype(F32), np.exp(sink.astype(np.float64) - m) / den, (m + np.log(den))


def _out(p, v):
    qc, _, n = p.shape
    return np.einsum("qgck,kgh->qgch", p.reshape(qc, KV_HEADS, GROUP, n), v).reshape(qc, HEADS, HEAD_DIM)


def _relerr(o, ref):
    return np.sqrt(((o.astype(np.float64) - ref) ** 2).sum(-1) / np.maximum((ref.astype(np.float64) ** 2).sum(-1), 1e-300))


def eval_arrays(k, v, q, r, sink, table, qpos, fmt_names, scale=float(INV_SQRT_128), extent=EXTENT, regions=None,
                chunk=4096, qchunk=8, progress=None):
    """Evaluate formats on one visit. Returns {fmt: dict of arrays}. Reference formats fp16, fp8, legacy are always run."""
    EXTENT_HOLDER[0] = extent
    regions = standard_regions() if regions is None else regions
    n = k.shape[0]
    n_q = q.shape[0]
    qpos = np.asarray(qpos)
    q32, sink32 = q.astype(F32), sink.astype(F32)
    bias = _bias_dense(r, table, qpos, n, extent)
    jj = np.arange(n)[None, :]
    valid_all = jj <= qpos[:, None]
    dist_all = qpos[:, None] - jj
    masks = {name: fn(valid_all, dist_all, jj) for name, fn in regions.items()}
    scale = F32(scale)

    def logits(fmt, dqk, qs, sl):
        qr = rotate(qs, fmt.krot)
        L = np.einsum("qgch,kgh->qgck", qr.reshape(len(qs), KV_HEADS, GROUP, HEAD_DIM), dqk).reshape(len(qs), HEADS, n)
        L = (L * scale + bias[sl]).astype(F32)
        return np.where(valid_all[sl][:, None, :], L, F32(-np.inf))

    order = list(REFS) + [f for f in fmt_names if f not in REFS]
    quant, results = {}, {}
    k32, v32 = k.astype(F32), v.astype(F32)
    for name in order:
        fmt = Fmt(name)
        if progress:
            progress(name)
        dqk, dqv, nk, nv = _quant_all(fmt, k, v, chunk)
        res = dict(nmse_k=nk, nmse_v=nv, rel=np.zeros((n_q, HEADS)), mae=np.zeros((n_q, HEADS)), kl=np.zeros((n_q, HEADS)))
        for rn in REFS[1:]:
            res["rel_vs_" + rn] = np.zeros((n_q, HEADS)); res["kl_vs_" + rn] = np.zeros((n_q, HEADS))
        for rg in masks:
            res["rel_" + rg] = np.zeros((n_q, HEADS))
        dv = dqv - v32
        quant[name] = (dqk, dqv)
        for a in range(0, n_q, qchunk):
            sl = slice(a, min(n_q, a + qchunk))
            qs, sk = q32[sl], sink32[sl]
            Lt = logits(fmt, dqk, qs, sl)
            refs = {}
            for rn in REFS:
                rf = Fmt(rn)
                rk, rv = quant[rn] if rn in quant else (None, None)
                if rk is None:
                    rk, rv = _quant_all(rf, k, v, chunk)[:2]
                    quant[rn] = (rk, rv)
                Lr = logits(rf, rk, qs, sl)
                pr, prs, lz = _softmax_parts(Lr, sk)
                refs[rn] = (Lr, pr, prs, lz, _out(pr, v32 if rn == "fp16" else rv))
            Lref, pref, _, _, oref = refs["fp16"]
            pt, pts, lzt = _softmax_parts(Lt, sk)
            ot = _out(pt, dqv)
            res["rel"][sl] = _relerr(ot, oref)
            vm = valid_all[sl][:, None, :]
            with np.errstate(invalid="ignore"):
                res["mae"][sl] = np.where(vm, np.abs(Lt - Lref), 0).sum(-1, dtype=np.float64) / vm.sum(-1)

            def kl(rn):
                Lr, pr, prs, lz = refs[rn][:4]
                with np.errstate(divide="ignore", invalid="ignore"):
                    t = np.where(pr > 0, pr * ((Lr - lz[..., None]) - (Lt - lzt[..., None])), 0.0)
                    ks = prs * ((sk - lz) - (sk - lzt))
                return t.sum(-1, dtype=np.float64) + ks
            res["kl"][sl] = kl("fp16")
            for rn in REFS[1:]:
                res["rel_vs_" + rn][sl] = _relerr(ot, refs[rn][4])
                res["kl_vs_" + rn][sl] = kl(rn)
            for rg, mk in masks.items():
                mq = mk[sl][:, None, :]
                Lc = np.where(mq, Lt, Lref)
                pc, _, _ = _softmax_parts(Lc, sk)
                oc = _out(pc, v32) + _out(np.where(mq, pc, F32(0)), dv)
                res["rel_" + rg][sl] = _relerr(oc, oref)
        results[name] = res
    return {f: results[f] for f in order}


# ---------------------------------------------------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------------------------------------------------


def _stat(a):
    a = np.asarray(a).ravel()
    return float(np.median(a)), float(np.percentile(a, 95)), float(a.mean())


def build_report(m, per_visit, outdir, fmt_names):
    """per_visit: list of (visit_id, results). Writes report.md and report.csv."""
    os.makedirs(outdir, exist_ok=True)
    visits = [v for v, _ in per_visit]
    fmts = list(per_visit[0][1].keys())
    regions = [k[4:] for k in per_visit[0][1][fmts[0]] if k.startswith("rel_") and not k.startswith("rel_vs_")]
    rows = []

    def add(scope, visit, head, fmt, metric, a):
        med, p95, mean = _stat(a)
        rows.append([scope, visit, head, fmt, metric, "%.6g" % med, "%.6g" % p95, "%.6g" % mean])

    for vid, res in per_visit:
        for f in fmts:
            r = res[f]
            for met in [k for k in r if k not in ("nmse_k", "nmse_v")]:
                add("visit", vid, "all", f, met, r[met])
                for h in range(HEADS):
                    add("qhead", vid, h, f, met, r[met][:, h])
            for kvh in range(KV_HEADS):
                add("kvhead_nmse", vid, kvh, f, "nmse_k", r["nmse_k"][kvh])
                add("kvhead_nmse", vid, kvh, f, "nmse_v", r["nmse_v"][kvh])
    with open(os.path.join(outdir, "report.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["scope", "visit", "head", "format", "metric", "median", "p95", "mean"])
        w.writerows(rows)

    def cat(f, key):
        return np.concatenate([res[f][key].ravel() for _, res in per_visit])

    def table(header, body):
        out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
        out += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
        return "\n".join(out) + "\n"

    md = ["# NVFP4 offline accuracy report\n",
          "Dump: n_pos=%d, visits=%s, sampled positions=%d%s. Everything below is measured on this dump with the CPU "
          "tool (no GPU). Reference is fp16 (the dump); the output gate is omitted.\n"
          % (m["n_pos"], visits, len(m["qpos"]), " (SYNTHETIC data, not model output)" if m.get("synthetic") else "")]
    leg = np.median(cat("legacy", "rel")) if "legacy" in fmts else None
    body = []
    for f in fmts:
        fm = Fmt(f)
        med, p95, _ = _stat(cat(f, "rel"))
        kmed, kp95, _ = _stat(cat(f, "kl"))
        gain = ("%.2fx" % (leg / med)) if leg and med > 0 else "-"
        body.append([f, fm.kv_bytes, "%+.0f%%" % (100 * (fm.kv_bytes / 160.0 - 1)), "%.3e" % np.median(np.concatenate([res[f]["nmse_k"] for _, res in per_visit])),
                     "%.3e" % np.median(np.concatenate([res[f]["nmse_v"] for _, res in per_visit])),
                     "%.3e" % med, "%.3e" % p95, "%.3e" % kmed, "%.3e" % kp95, "%.3e" % np.median(cat(f, "mae")), gain])
    md.append("## Summary over all visits (median / p95 over sampled positions x query heads)\n")
    md.append(table(["format", "K+V B/pos/head", "bytes vs legacy", "K NMSE", "V NMSE", "rel out err med", "rel out err p95",
                     "KL med", "KL p95", "logit MAE med", "gain vs legacy (rel err)"], body))
    md.append("## Relative output error vs the fp8 format and vs legacy NVFP4 (median)\n")
    md.append(table(["format", "rel vs fp8", "KL vs fp8", "rel vs legacy", "KL vs legacy"],
                    [[f] + ["%.3e" % np.median(cat(f, k)) for k in ("rel_vs_fp8", "kl_vs_fp8", "rel_vs_legacy", "kl_vs_legacy")] for f in fmts]))
    md.append("## Per visit: median relative output error\n")
    md.append(table(["visit"] + fmts, [[vid] + ["%.3e" % np.median(res[f]["rel"]) for f in fmts] for vid, res in per_visit]))
    md.append("## Per query head: median relative output error (all visits)\n")
    md.append(table(["q head (kv head)"] + fmts,
                    [["%d (%d)" % (h, h // GROUP)] + ["%.3e" % np.median(np.concatenate([res[f]["rel"][:, h] for _, res in per_visit])) for f in fmts]
                     for h in range(HEADS)]))
    md.append("## Per kv head: median K NMSE / V NMSE (all visits)\n")
    md.append(table(["kv head"] + ["%s K" % f for f in fmts] + ["%s V" % f for f in fmts],
                    [[h] + ["%.2e" % np.median([res[f]["nmse_k"][h] for _, res in per_visit]) for f in fmts] +
                     ["%.2e" % np.median([res[f]["nmse_v"][h] for _, res in per_visit]) for f in fmts] for h in range(KV_HEADS)]))
    md.append("## Region oracle substitution: median relative output error\n"
              "The format is applied only to keys (and values) in the region, fp16 elsewhere. Regions: first64 = positions "
              "0..63, near = within the last %d positions before the query (excluding first64), rest = everything else.\n" % EXTENT_HOLDER[0])
    md.append(table(["format", "all keys"] + regions, [[f, "%.3e" % np.median(cat(f, "rel"))] + ["%.3e" % np.median(cat(f, "rel_" + rg)) for rg in regions] for f in fmts]))
    md.append("fp16 storage of the dump adds <= 2^-11 relative error, three orders below the NVFP4 error.\n")
    with open(os.path.join(outdir, "report.md"), "w") as fh:
        fh.write("\n".join(md))


def run_dump(path, outdir, fmt_names, visit_ids=None, chunk=4096):
    m, visits = read_dump(path)
    EXTENT_HOLDER[0] = m["extent"]
    per_visit = []
    for d in visits:
        vid = d["info"]["visit"]
        if visit_ids is not None and vid not in visit_ids:
            continue
        print("visit %d ..." % vid, flush=True)
        res = eval_arrays(d["k"], d["v"], d["q"], d["r"], d["sink"], d["table"], m["qpos"], fmt_names,
                          scale=m.get("scale", float(INV_SQRT_128)), extent=m["extent"], chunk=chunk,
                          progress=lambda n: print("  format", n, flush=True))
        per_visit.append((vid, res))
    build_report(m, per_visit, outdir, fmt_names)
    print("wrote", os.path.join(outdir, "report.md"), "and report.csv")


# ---------------------------------------------------------------------------------------------------------------------
# Selftest
# ---------------------------------------------------------------------------------------------------------------------

_failed = []


def check(name, ok, detail=""):
    print("%s: %s%s" % (name, "PASS" if ok else "FAIL", (" (" + detail + ")") if detail and not ok else ""))
    if not ok:
        _failed.append(name)


def selftest():
    rng = np.random.default_rng(7)
    # E4M3
    enc = lambda x: int(e4m3_encode_mag(np.array([x]))[0])
    check("e4m3 0x38 = 1.0", E4_VALS[0x38] == 1.0)
    check("e4m3 0x7e = 448", E4_VALS[0x7e] == 448.0)
    check("e4m3 0x01 = 2^-9", E4_VALS[0x01] == 2.0 ** -9)
    check("e4m3 126 positive finite values", len(E4_VALS) - 1 == 126 and np.all(np.diff(E4_VALS) > 0))
    check("e4m3 saturates 1e9 to 448", E4_VALS[enc(1e9)] == 448.0 and enc(1e9) == 126)
    check("e4m3 tie 1.0625 rounds to even 0x38", enc(1.0625) == 0x38)
    check("e4m3 tie 1.1875 rounds to even 0x3a", enc(1.1875) == 0x3a)
    check("e4m3 tie 2^-10 rounds to code 0", enc(2.0 ** -10) == 0 and enc(2.0 ** -10 * 1.0001) == 1)
    # E2M1
    # midpoint -> (code just below, code at the midpoint (even code), code just above)
    mid_codes = {0.25: (0, 0, 1), 0.75: (1, 2, 2), 1.25: (2, 2, 3), 1.75: (3, 4, 4), 2.5: (4, 4, 5), 3.5: (5, 6, 6), 5.0: (6, 6, 7)}
    ok = True
    for mv, (c_lo, c_mid, c_hi) in mid_codes.items():
        lo = F32(np.nextafter(F32(mv), F32(0))); hi = F32(np.nextafter(F32(mv), F32(10)))
        got = [int(e2m1_code(np.array([t], dtype=F32))[0]) for t in (lo, F32(mv), hi)]
        ok &= got == [c_lo, c_mid, c_hi]
    ok &= int(e2m1_code(np.array([-0.75], dtype=F32))[0]) == 10 and int(e2m1_code(np.array([100.0], dtype=F32))[0]) == 7
    check("e2m1 codes at every midpoint and just above/below", bool(ok))
    # WHT
    x = rng.standard_normal((50, HEAD_DIM)).astype(F32)
    for nm, fn in (("wht128", wht128), ("wht16", wht16)):
        y = fn(x)
        check(nm + " involution and norm", np.abs(fn(y) - x).max() < 1e-6 and np.allclose(np.linalg.norm(y, axis=-1), np.linalg.norm(x, axis=-1), rtol=1e-6))
    h = wht128(np.eye(HEAD_DIM, dtype=F32))
    check("wht128 orthonormal", np.abs(h @ h.T - np.eye(HEAD_DIM)).max() < 1e-6)
    # fp16 exact
    xs = rng.standard_normal((10, HEAD_DIM)).astype(F32)
    check("fp16 format zero error", np.array_equal(Fmt("fp16").quant_k(xs)[1], xs))
    # block quantizer properties
    g = rng.standard_normal((10000, 16)).astype(F32) * F32(rng.uniform(0.01, 5))
    ht = (rng.standard_t(2, (10000, 16)) * rng.uniform(0.01, 5)).astype(F32)
    blocks = np.concatenate([g, ht])
    dq = {b: quantize_blocks(b, blocks)[0] for b in ("legacy", "f6", "mse")}
    sse = {b: ((dq[b].astype(np.float64) - blocks) ** 2).sum(1) for b in dq}
    tol = lambda a: a * (1 + 1e-5) + 1e-30
    check("20000 blocks: SSE(mse) <= SSE(f6) <= SSE(legacy) per block",
          bool(np.all(sse["mse"] <= tol(sse["f6"])) and np.all(sse["f6"] <= tol(sse["legacy"]))),
          "mse>f6 %d, f6>legacy %d" % ((sse["mse"] > tol(sse["f6"])).sum(), (sse["f6"] > tol(sse["legacy"])).sum()))
    # Deviation from the plan text: on the t(2) heavy-tailed set alone mse < legacy holds on only ~46 % of blocks (the others
    # tie: the outlier fixes the scale and no candidate changes the codes), so the majority is asserted on the pooled set
    # and on gaussian blocks; the heavy-tailed fraction is printed and the total heavy-tailed SSE must still drop.
    lt = lambda b, sl_: sse[b][sl_] < sse["legacy"][sl_] * (1 - 1e-6)
    gs, hs, allb = slice(0, 10000), slice(10000, 20000), slice(0, 20000)
    print("info: mse strictly better than legacy on %.1f%% gaussian, %.1f%% heavy-tailed blocks; total heavy-tailed SSE ratio %.4f"
          % (100 * lt("mse", gs).mean(), 100 * lt("mse", hs).mean(), sse["mse"][hs].sum() / sse["legacy"][hs].sum()))
    check("mse < legacy on a strict majority of the pooled gaussian + heavy-tailed blocks",
          lt("mse", allb).mean() > 0.5 and lt("mse", gs).mean() > 0.5 and sse["mse"][hs].sum() < sse["legacy"][hs].sum(),
          "pooled %.3f" % lt("mse", allb).mean())
    leg_dq, codes, sc = legacy_blocks(blocks)
    s = E4_VALS32[sc][:, None].astype(np.float64)
    t = np.clip(blocks / s, -6, 6)
    gap = np.where(np.abs(t) <= 2, 0.5, np.where(np.abs(t) <= 4, 1.0, 2.0))
    bound = 0.5 * gap * s + np.maximum(np.abs(blocks) - 6 * s, 0) + 1e-6 * np.abs(blocks)
    check("legacy error within the scale-rounding bound", bool(np.all(np.abs(leg_dq - blocks) <= bound + 1e-30)))
    z = quantize_blocks("legacy", np.zeros((1, 16), dtype=F32))
    check("legacy all-zero block: scale floor 6*2^-9 -> code 0x01.. finite", bool(np.all(z[0] == 0) and 1 <= int(z[2][0]) <= 126))
    # attention
    n_pos, n_q, ext = 200, 12, 64
    sv = synthetic_visit(rng, n_pos, n_q, ext)
    qpos = np.sort(rng.choice(np.arange(5, n_pos), n_q, replace=False))
    allr = {"all": lambda valid, dist, j: valid, "none": lambda valid, dist, j: np.zeros_like(valid)}
    fm = ["fp16", "fp8", "legacy", "legacy+r16", "legacy+r0", "mse"]
    res = eval_arrays(sv["k"], sv["v"], sv["q"], sv["r"], sv["sink"], sv["table"], qpos, fm, extent=ext, regions=allr, chunk=64, qchunk=5)
    check("attention: fp16 format reproduces the reference exactly",
          all(float(np.abs(res["fp16"][k]).max()) == 0.0 for k in ("rel", "mae", "kl", "nmse_k", "nmse_v")))
    lr = res["legacy"]["rel"]
    check("attention: legacy relative error nonzero, median below 0.5", bool(lr.min() > 0 and np.median(lr) < 0.5),
          "min %g median %g max %g" % (lr.min(), np.median(lr), lr.max()))
    check("attention: legacy error larger than fp8, smaller variants finite", np.median(res["fp8"]["rel"]) < np.median(lr) and np.isfinite(res["mse"]["rel"]).all())
    q32, k32 = sv["q"].astype(F32).reshape(-1, HEAD_DIM)[:200], sv["k"].astype(F32).reshape(-1, HEAD_DIM)[:200]
    base = np.einsum("ad,bd->ab", q32, k32)
    worst = max(np.abs(np.einsum("ad,bd->ab", rotate(q32, rk), rotate(k32, rk)) - base).max() for rk in ("r128", "r16", "r0"))
    check("rotations r128/r16/r0 leave unquantized logits unchanged (1e-4)", worst < 1e-4, "worst %g" % worst)
    check("region substitution R = all keys equals full-format error", np.allclose(res["legacy"]["rel_all"], res["legacy"]["rel"], atol=1e-5, rtol=1e-4))
    check("region substitution R = empty gives 0", float(np.abs(res["legacy"]["rel_none"]).max()) == 0.0)
    # synthetic dump roundtrip
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        m, arrs = write_synthetic_dump(td, n_pos=300, n_visits=2, n_q=8)
        m2, vis = read_dump(td)
        same = all(np.array_equal(a[k], d[k]) for a, d in zip(arrs, vis) for k in ("k", "v", "q", "r", "sink", "table"))
        sizes = sum(os.path.getsize(os.path.join(td, f)) for f in os.listdir(td) if f != "manifest.json") + 4 * len(m["qpos"])
        check("synthetic dump write/read roundtrip and size", same and m2["qpos"] == m["qpos"] and sizes == dump_size(m2), "%d vs %d" % (sizes, dump_size(m2)))
        out = os.path.join(td, "rep")
        run_dump(td, out, ["fp16", "fp8", "legacy", "mse"], chunk=128)
        check("end-to-end report written", os.path.getsize(os.path.join(out, "report.md")) > 0 and os.path.getsize(os.path.join(out, "report.csv")) > 0)
    full = dict(n_pos=32768, n_visits=8, kv_heads=8, head_dim=128, heads=24, rel=16, extent=1024, qpos=list(range(64)))
    check("full dump size 1,078,247,680 B from the manifest geometry", dump_size(full) == 1078247680, str(dump_size(full)))
    print("selftest: %s" % ("FAILED: " + ", ".join(_failed) if _failed else "all checks PASS"))
    return 1 if _failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump", help="dump directory to evaluate")
    ap.add_argument("--out", help="output directory for report.md and report.csv")
    ap.add_argument("--formats", help="comma list; default " + ",".join(DEFAULT_FORMATS))
    ap.add_argument("--visits", help="comma list of visit ids (default all)")
    ap.add_argument("--chunk", type=int, default=4096, help="keys per quantization chunk (RAM bound)")
    ap.add_argument("--synthetic-dump", metavar="DIR", help="write a small synthetic dump to DIR and exit")
    ap.add_argument("--synthetic-n-pos", type=int, default=300)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.synthetic_dump:
        m, _ = write_synthetic_dump(a.synthetic_dump, n_pos=a.synthetic_n_pos)
        print("wrote synthetic dump to %s (%d B, n_pos=%d)" % (a.synthetic_dump, dump_size(m), m["n_pos"]))
        return 0
    if not a.dump or not a.out:
        ap.error("--dump and --out are required (or --selftest / --synthetic-dump)")
    fmts = a.formats.split(",") if a.formats else DEFAULT_FORMATS
    run_dump(a.dump, a.out, fmts, [int(x) for x in a.visits.split(",")] if a.visits else None, a.chunk)
    return 0


if __name__ == "__main__":
    sys.exit(main())
