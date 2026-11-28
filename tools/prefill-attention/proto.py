#!/usr/bin/env python3
"""Numerics prototype for FP8 prompt attention of Inkling 2 Mini (CPU only, numpy only, no CUDA, no GPU).

Emulates the planned Basalt kernel `attn_prompt_fp8_kernel` (stage 1: block-scaled E4M3 MMA for QK and PV) and the stage 2
variant with an NVFP4 QK, and measures the error against an fp64 reference.  Data is synthetic unless --dump is given.

  proto.py --selftest
  proto.py --sweep --out DIR [--max-keys N] [--heads N]
  proto.py --sweep-extra --out DIR
  proto.py --table RESULTS_DIR
  proto.py --dump DIR [--visits 0,1] [--out DIR]      (dump format of tools/nvfp4-accuracy/nvfp4_eval.py on branch nvfp4-accuracy)

Kernel recipe emulated (Qwen engine attention.cu 956-963, 1127-1128; Basalt kv_fp4.cuh for the NVFP4 rows):
  S_int = E4M3(Q row) . E4M3(K)  (exact, accumulated in fp32 by the MMA), s = S_int * (sq * scale * log2e) + bias * log2e
  32-key absolute-aligned tiles, fp32 online softmax in base 2, P = E4M3(256 * 2^(s - m)), l from the rounded P,
  O += P . E4M3(V), the factor 256 cancels in O / (l + 256 * 2^(sink - m)).
Sums of E4M3 products are exact in fp64 (span < 53 bits), so they are computed in fp64 and rounded once to fp32; this makes
the emulation independent of BLAS blocking, which the chunk-invariance selftest needs.  Hardware accumulates in its own order.
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

F32 = np.float32
F64 = np.float64
HEAD_DIM = 128
KV_HEADS = 8
HEADS = 24
GROUP = HEADS // KV_HEADS
REL = 16
EXTENT = 1024
TILE = 32
LOG2E = F32(1.4426950408889634)
SCALE = F32(0.08838834764831845)  # 1/sqrt(128)
SCALE_FLOOR = F32(6.0 * 2.0 ** -9)
E2M1_VALUES = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0], dtype=F64)
SEED = 20261201
PROFILES = ["base", "vmean", "sink"]


# ---------------------------------------------------------------- number formats
def e4m3_round(x):
    """Nearest E4M3 value, ties to even, saturated at +-448 (cvt.rn.satfinite.e4m3); subnormal step 2^-9. Returns float32."""
    x = np.asarray(x, dtype=F64)
    a = np.minimum(np.abs(x), 448.0)
    _, e = np.frexp(a)
    step = np.ldexp(1.0, np.maximum(e - 1, -6) - 3)
    q = np.minimum(np.rint(a / step) * step, 448.0)
    return np.copysign(q, x).astype(F32)


def e2m1_code(x):
    """(magnitude index 0..7, sign) with the thresholds and ties of kv4_e2m1_code in kv_fp4.cuh."""
    x = np.asarray(x, dtype=F32)
    a = np.abs(x)
    m = np.select([a <= 0.25, a < 0.75, a <= 1.25, a < 1.75, a <= 2.5, a < 3.5, a <= 5.0], [0, 1, 2, 3, 4, 5, 6], 7)
    return m, np.signbit(x)


def e2m1_round(x):
    m, s = e2m1_code(x)
    v = E2M1_VALUES[m]
    return np.where(s, -v, v).astype(F32)


def hadamard_matrix(n=HEAD_DIM):
    h = np.ones((1, 1), dtype=F64)
    while h.shape[0] < n:
        h = np.block([[h, h], [h, -h]])
    return h / np.sqrt(n)


_H128 = hadamard_matrix()


def hadamard(x):
    """Normalized 128-point Hadamard on the last axis (orthonormal, its own inverse)."""
    return (np.asarray(x, dtype=F64) @ _H128).astype(F32)


def f16_round(x):
    return np.asarray(x, dtype=F32).astype(np.float16).astype(F32)


def nvfp4_quant(x):
    """NVFP4 rows of 128 values as kv_fp4.cuh writes them: per 16 values scale = E4M3(max(amax, 6*2^-9)/6), codes
    rne_e2m1(clamp(x/scale, -6, 6)). Returns the exact decoded values (code * scale, float32, exact)."""
    x = np.asarray(x, dtype=F32)
    g = x.reshape(x.shape[:-1] + (HEAD_DIM // 16, 16))
    amax = np.abs(g).max(-1, keepdims=True)
    s = e4m3_round(np.maximum(amax, SCALE_FLOOR) / F32(6.0))
    c = np.clip(g / s, F32(-6.0), F32(6.0))
    return (e2m1_round(c) * s).reshape(x.shape)


# ---------------------------------------------------------------- caches
class Cache:
    """One KV head's cache: K16/V16 are the f16 values the f16 kernel reads (K in the rotated frame for nvfp4), K8/V8 what the
    FP8 kernel feeds the MMA, K4 the exact NVFP4 keys (nvfp4 only)."""


def build_cache(kind, k, v):
    c = Cache()
    c.kind = kind
    c.rot = kind == "nvfp4"
    if kind == "fp8":
        c.K16 = e4m3_round(k)
        c.V16 = e4m3_round(v)
        c.K4 = None
    elif kind == "nvfp4":
        c.K4 = nvfp4_quant(hadamard(k))
        c.K16 = f16_round(c.K4)
        c.V16 = f16_round(nvfp4_quant(v))
    else:
        raise ValueError(kind)
    c.K8 = e4m3_round(c.K16)
    c.V8 = e4m3_round(c.V16)
    c.K8_64 = c.K8.astype(F64)
    c.V8_64 = c.V8.astype(F64)
    c.K4_64 = None if c.K4 is None else c.K4.astype(F64)
    return c


# ---------------------------------------------------------------- attention
def bias_block(pos, r, table, j0, j1):
    """Relative bias r . table[:, p - j] for 0 <= p - j < 1024 (else 0), float32, summed in a fixed order over the 16 states."""
    j = np.arange(j0, j1)
    d = pos[:, None] - j[None, :]
    ok = (d >= 0) & (d < EXTENT)
    tab = table[:, np.where(ok, d, 0)]
    b = np.zeros(d.shape, dtype=F32)
    for c in range(REL):
        b = b + r[:, c:c + 1] * tab[c]
    return np.where(ok, b, F32(0.0))


def attn_ref(q, pos, r, table, sink, K, V, n_keys, scale=SCALE):
    """fp64 reference. q [R3,128], pos [R3], r [R3,16], sink [R3] (natural log units), K/V [N,128]. Sink only in the denominator."""
    q = q.astype(F64)
    s = (q @ K[:n_keys].astype(F64).T) * F64(scale)
    lo = max(0, int(pos.min()) - EXTENT + 1)
    hi = min(n_keys, int(pos.max()) + 1)
    if hi > lo:
        s[:, lo:hi] += bias_block(pos, r, table, lo, hi).astype(F64)
    s[np.arange(n_keys)[None, :] > pos[:, None]] = -np.inf
    sk = sink.astype(F64)
    m = np.maximum(s.max(1), sk)
    s -= m[:, None]
    np.exp(s, out=s)
    den = s.sum(1) + np.exp(sk - m)
    return ((s @ V[:n_keys].astype(F64)) / den[:, None]).astype(F32)


def quant_q(q, mode):
    """Q rows to E4M3. Returns (integer-side operand as float64, per-row scale for S (float32 [R3]))."""
    q = np.asarray(q, dtype=F32)
    if mode == "row":
        amax = np.abs(q).max(1)
        inv = np.where(amax > 0, F32(448.0) / np.where(amax > 0, amax, F32(1.0)), F32(0.0)).astype(F32)
        q8 = e4m3_round(q * inv[:, None])
        return q8.astype(F64), (amax / F32(448.0)).astype(F32)
    if mode == "ue8m0x32":
        g = q.reshape(q.shape[0], HEAD_DIM // 32, 32)
        amax = np.abs(g).max(-1, keepdims=True)
        ratio = amax.astype(F64) / 448.0
        sb = np.where(amax > 0, np.exp2(np.ceil(np.log2(np.where(ratio > 0, ratio, 1.0)))), 1.0)
        q8 = e4m3_round(g.astype(F64) / sb)
        return (q8.astype(F64) * sb).reshape(q.shape), np.ones(q.shape[0], dtype=F32)
    raise ValueError(mode)


def quant_q_fp4(q):
    """Stage 2 Q: per row gs = amax/(6*448), per 16 dims sf = E4M3(bm * (1/gs) / 6), codes rne_e2m1(x / (gs*sf))
    (attention.cu 1064-1097). Returns the decoded operand without gs (float64) and gs as the row scale."""
    q = np.asarray(q, dtype=F32)
    amax = np.abs(q).max(1)
    gs = (amax * F32(1.0 / (6.0 * 448.0))).astype(F32)
    ig = np.where(gs > 0, F32(1.0) / np.where(gs > 0, gs, F32(1.0)), F32(0.0)).astype(F32)
    g = q.reshape(q.shape[0], HEAD_DIM // 16, 16)
    bm = np.abs(g).max(-1, keepdims=True)
    sf = e4m3_round(bm * ig[:, None, None] * F32(1.0 / 6.0))
    inv = np.where(sf > 0, ig[:, None, None] / np.where(sf > 0, sf, F32(1.0)), F32(0.0)).astype(F32)
    codes = e2m1_round(g * inv)
    return (codes.astype(F64) * sf.astype(F64)).reshape(q.shape), gs


def attn_fp8_emulated(q, pos, r, table, sink, cache, n_keys, q_mode="row", l_mode="rounded", qk="fp8", p_round=True,
                      scale=SCALE):
    """The stage 1 (qk='fp8') or stage 2 (qk='fp4qk', nvfp4 cache only) kernel. Shapes as attn_ref. Rows are independent:
    only per-row scales, absolute-aligned 32-key tiles."""
    R3 = q.shape[0]
    if qk == "fp4qk":
        if cache.K4_64 is None:
            raise ValueError("fp4qk needs an nvfp4 cache")
        qop, rowscale = quant_q_fp4(q)
        kop = cache.K4_64
        c_row = (rowscale * F32(scale) * LOG2E).astype(F32)
    else:
        qop, rowscale = quant_q(q, q_mode)
        kop = cache.K8_64
        c_row = (rowscale * F32(scale) * LOG2E).astype(F32)
    s_int = np.empty((R3, n_keys), dtype=F32)
    for j in range(0, n_keys, 8192):
        s_int[:, j:j + 8192] = (qop @ kop[j:min(j + 8192, n_keys)].T).astype(F32)
    m = np.full(R3, -np.inf, dtype=F32)
    l = np.zeros(R3, dtype=F32)
    o = np.zeros((R3, HEAD_DIM), dtype=F32)
    pmin, pmax = int(pos.min()), int(pos.max())
    sink2 = (sink.astype(F32) * LOG2E).astype(F32)
    ninf = F32(-np.inf)
    one = F32(1.0)
    for t in range(pmax // TILE + 1):
        j0 = t * TILE
        j1 = min(j0 + TILE, n_keys)
        if j1 <= j0:
            break
        s = s_int[:, j0:j1] * c_row[:, None]
        if j1 - 1 > pmin - EXTENT:
            s = s + bias_block(pos, r, table, j0, j1) * LOG2E
        s = np.where(np.arange(j0, j1)[None, :] <= pos[:, None], s, ninf).astype(F32)
        mn = np.maximum(m, s.max(1))
        fin = np.isfinite(mn)
        ca = np.where(fin, np.exp2(np.where(fin, m - mn, F32(0.0))), one).astype(F32)
        p = np.exp2(np.where(fin[:, None], s - mn[:, None] + F32(8.0), ninf)).astype(F32)
        p8 = e4m3_round(p) if p_round else p
        lsrc = p if l_mode == "unrounded" else p8
        l = (l * ca + lsrc.astype(F64).sum(1).astype(F32)).astype(F32)
        pv = (p8.astype(F64) @ cache.V8_64[j0:j1]).astype(F32)
        o = (o * ca[:, None] + pv).astype(F32)
        m = mn
    den = (l + F32(256.0) * np.exp2(sink2 - m)).astype(F32)
    return (o / den[:, None]).astype(F32)


# ---------------------------------------------------------------- synthetic data
def synth_head(rng, n_keys, hscale, vmean=False):
    """One KV head: heavy-tailed channels (lognormal channel scale plus a few outlier channels), head scale spread."""
    ch = np.exp(rng.normal(0.0, 0.8, HEAD_DIM))
    ch[rng.choice(HEAD_DIM, 3, replace=False)] *= 8.0
    k = (rng.standard_normal((n_keys, HEAD_DIM)) * ch * hscale).astype(F32)
    cv = np.exp(rng.normal(0.0, 0.3, HEAD_DIM))
    v = (rng.standard_normal((n_keys, HEAD_DIM)) * cv * hscale).astype(F32)
    if vmean:   # profile 'vmean': a per-channel mean of about 2 sigma, so near-uniform attention does not average V to zero
        v += (rng.normal(2.0, 1.0, HEAD_DIM) * cv * hscale).astype(F32)
    return f16_round(k), f16_round(v)


def synth_queries(rng, n_rows):
    ch = np.exp(rng.normal(0.0, 0.8, (HEADS, HEAD_DIM)))
    ch[:, rng.choice(HEAD_DIM, 3, replace=False)] *= 6.0
    return (rng.standard_normal((n_rows, HEADS, HEAD_DIM)) * ch).astype(F32)


def synth_case(n_keys, n_rows, std, seed=SEED, profile="base"):
    """Deterministic synthetic inputs. Q is scaled per head so the logit std (q.k/sqrt(128)) over a key sample equals `std`.
    Returns a dict with q [R,24,128], pos [R], r [R,24,16], table [16,1024], sink [24], and a K/V generator per KV head."""
    rng = np.random.default_rng([seed, n_keys, int(std * 10)] if profile == "base" else [seed, n_keys, int(std * 10), 1 + PROFILES.index(profile)])
    n_rows = min(n_rows, n_keys)
    pos = np.arange(n_keys - n_rows, n_keys)
    q = synth_queries(rng, n_rows)
    hscales = np.exp(rng.normal(0.0, 0.5, KV_HEADS))
    d = np.arange(EXTENT)
    table = (rng.normal(0.0, 0.5, (REL, 1)) * np.exp(-d / 256.0)[None, :] * np.cos(d[None, :] * rng.uniform(0.01, 0.2, (REL, 1)))).astype(F32)
    r = (rng.normal(0.0, 0.2, (n_rows, HEADS, REL))).astype(F32)
    sink = (rng.normal(0.0, 1.0, HEADS) * std).astype(F32)
    if profile == "sink":   # sink logit about 3 std above the typical key logit: the sink takes a large share of the softmax
        sink = (sink + 3.0 * std).astype(F32)
    head_seeds = [int(x) for x in rng.integers(0, 2 ** 31, KV_HEADS)]
    case = dict(n_keys=n_keys, n_rows=n_rows, std=std, q=q, pos=pos, r=r, table=table, sink=sink,
                hscales=hscales, head_seeds=head_seeds, vmean=profile == "vmean")
    # normalise Q so the logit std is `std` for every head, measured on a fixed key sample
    for g in range(KV_HEADS):
        k, _ = synth_kv(case, g)
        idx = np.linspace(0, n_keys - 1, min(n_keys, 4096)).astype(int)
        for h in range(GROUP):
            sh = (q[:, g * GROUP + h].astype(F64) @ k[idx].astype(F64).T) * float(SCALE)
            q[:, g * GROUP + h] *= F32(std / sh.std())
    case["q"] = f16_round(q)
    return case


def synth_kv(case, g):
    rng = np.random.default_rng(case["head_seeds"][g])
    return synth_head(rng, case["n_keys"], case["hscales"][g], case.get("vmean", False))


def case_inputs(case, g, rot):
    """Rows of KV head g's three query heads, flattened to [R*3,...] (row-major over (row, head)); Q rotated for nvfp4."""
    R = case["n_rows"]
    hs = slice(g * GROUP, (g + 1) * GROUP)
    q = case["q"][:, hs].reshape(R * GROUP, HEAD_DIM)
    if rot:
        q = hadamard(q)
    pos = np.repeat(case["pos"], GROUP)
    r = case["r"][:, hs].reshape(R * GROUP, REL)
    sink = np.tile(case["sink"][hs], R)
    return q, pos, r, sink


# ---------------------------------------------------------------- dump loader
def load_dump(path):
    """Reads the nvfp4_eval.py dump (manifest.json, visit{v}_k/v/q.f16, _r/_sink/_table.f32). Returns a manifest dict."""
    with open(os.path.join(path, "manifest.json")) as f:
        man = json.load(f)
    man["_path"] = path
    return man


def dump_visit(man, v):
    p, n, nq = man["_path"], man["n_pos"], len(man["qpos"])
    kvh, hd, hh, rel, ext = man["kv_heads"], man["head_dim"], man["heads"], man["rel"], man["extent"]
    if (kvh, hd, hh, rel, ext) != (KV_HEADS, HEAD_DIM, HEADS, REL, EXTENT):
        raise ValueError("dump shape differs from Inkling 2 Mini")
    rd = lambda name, dt, shape: np.fromfile(os.path.join(p, "visit%d_%s" % (v, name)), dtype=dt).reshape(shape)
    return dict(k=rd("k.f16", "<f2", (n, kvh, hd)).astype(F32), v=rd("v.f16", "<f2", (n, kvh, hd)).astype(F32),
                q=rd("q.f16", "<f2", (nq, hh, hd)).astype(F32), r=rd("r.f32", "<f4", (nq, hh, rel)),
                sink=rd("sink.f32", "<f4", (nq, hh)), table=rd("table.f32", "<f4", (rel, ext)),
                pos=np.array(man["qpos"], dtype=np.int64))


# ---------------------------------------------------------------- metrics and sweep
def metrics(out, ref):
    out = out.astype(F64)
    ref = ref.astype(F64)
    d = out - ref
    rms = np.sqrt((ref ** 2).mean())
    rown = np.sqrt((d ** 2).sum(-1)) / np.maximum(np.sqrt((ref ** 2).sum(-1)), 1e-300)
    return dict(rel_l2=float(np.linalg.norm(d) / np.linalg.norm(ref)), maxabs_over_rms=float(np.abs(d).max() / rms),
                max_row_rel=float(rown.max()))


VARIANTS = [
    ("default", dict(q_mode="row", l_mode="rounded", qk="fp8")),
    ("q_ue8m0x32", dict(q_mode="ue8m0x32", l_mode="rounded", qk="fp8")),
    ("l_unrounded", dict(q_mode="row", l_mode="unrounded", qk="fp8")),
    ("fp4qk", dict(q_mode="row", l_mode="rounded", qk="fp4qk")),
]


def run_case(kind, n_keys, std, n_rows=64, heads=KV_HEADS, profile="base"):
    """All variants on one (cache, keys, std) case. Returns rows (dicts) for the CSV."""
    case = synth_case(n_keys, n_rows, std, profile=profile)
    R = case["n_rows"]
    shape = (R, heads * GROUP, HEAD_DIM)
    outs = {name: np.zeros(shape, dtype=F32) for name, _ in VARIANTS}
    ref_a = np.zeros(shape, dtype=F32)   # fp64 on the same cache values (f16 values of the cache)
    ref_b = np.zeros(shape, dtype=F32)   # fp64 on unquantised fp16 K/V
    for g in range(heads):
        k, v = synth_kv(case, g)
        cache = build_cache(kind, k, v)
        q, pos, r, sink = case_inputs(case, g, cache.rot)
        qb, _, _, _ = case_inputs(case, g, False)
        cs = slice(g * GROUP, (g + 1) * GROUP)
        ref_a[:, cs] = attn_ref(q, pos, r, case["table"], sink, cache.K16, cache.V16, n_keys).reshape(R, GROUP, HEAD_DIM)
        ref_b[:, cs] = attn_ref(qb, pos, r, case["table"], sink, k, v, n_keys).reshape(R, GROUP, HEAD_DIM)
        for name, opt in VARIANTS:
            if opt["qk"] == "fp4qk" and kind != "nvfp4":
                continue
            outs[name][:, cs] = attn_fp8_emulated(q, pos, r, case["table"], sink, cache, n_keys, **opt).reshape(R, GROUP, HEAD_DIM)
    # the f16 kernel's own error against the unquantised reference is the KV format error
    rows = []
    sel = slice(0, heads * GROUP)
    entries = [("kv_format_only", ref_a)] + [(n, outs[n]) for n, o in VARIANTS if not (o["qk"] == "fp4qk" and kind != "nvfp4")]
    for name, out in entries:
        row = dict(cache=kind, n_keys=n_keys, std=std, rows=R, variant=name)
        if profile != "base":
            row["variant"] = "%s/%s" % (profile, name)
        if name != "kv_format_only":
            for tag, ref in (("a", ref_a), ("b", ref_b)):
                mt = metrics(out[:, sel], ref[:, sel])
                for key, val in mt.items():
                    row["%s_%s" % (key, tag)] = val
        else:
            mt = metrics(out[:, sel], ref_b[:, sel])
            for key, val in mt.items():
                row["%s_b" % key] = val
        rows.append(row)
    return rows


FIELDS = ["cache", "n_keys", "std", "rows", "variant", "rel_l2_a", "maxabs_over_rms_a", "max_row_rel_a",
          "rel_l2_b", "maxabs_over_rms_b", "max_row_rel_b"]


def fmt_row(row):
    return {k: ("%.6e" % row[k] if isinstance(row.get(k), float) else row.get(k, "")) for k in FIELDS}


def write_results(rows, out, notes):
    os.makedirs(out, exist_ok=True)
    frows = [fmt_row(r) for r in rows]
    with open(os.path.join(out, "summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(frows)
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(dict(data="synthetic", seed=SEED, notes=notes, fields=FIELDS, rows=frows), f, indent=1, sort_keys=True)
        f.write("\n")


def sweep(out, max_keys, heads, key_counts=(4096, 32768, 262144), stds=(1, 3, 6)):
    rows, not_run = [], []
    for n in key_counts:
        if n > max_keys:
            not_run.append(n)
            continue
        for kind in ("fp8", "nvfp4"):
            for std in stds:
                rows += run_case(kind, n, std, heads=heads)
                print("done cache=%s keys=%d std=%g" % (kind, n, std), file=sys.stderr, flush=True)
    notes = dict(not_run_key_counts=not_run, kv_heads_simulated=heads, sampled_rows=64,
                 metrics="rel_l2 = |o-ref|/|ref|; maxabs_over_rms = max|o-ref|/rms(ref); max_row_rel = max over (row, head) of "
                         "|o-ref|/|ref| per 128-vector. a = fp64 on the same cache values; b = fp64 on unquantised fp16 K/V")
    write_results(rows, out, notes)
    return rows


def markdown_table(directory):
    """The summary.csv of a sweep as a markdown table with the CSV's own number strings."""
    with open(os.path.join(directory, "summary.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    cols = ["cache", "n_keys", "std", "variant", "rel_l2_a", "maxabs_over_rms_a", "max_row_rel_a", "rel_l2_b", "maxabs_over_rms_b",
            "max_row_rel_b"]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(r[c] if r[c] else "-" for c in cols) + " |" for r in rows]
    return "\n".join(out)


def sweep_extra(out, heads, key_counts=(4096, 32768), stds=(1, 3, 6)):
    """Profiles 'vmean' (nonzero-mean V) and 'sink' (sink-heavy) next to the base data; variant names get a profile/ prefix."""
    rows = []
    for prof in PROFILES[1:]:
        for n in key_counts:
            for kind in ("fp8", "nvfp4"):
                for std in stds:
                    rows += run_case(kind, n, std, heads=heads, profile=prof)
                    print("done profile=%s cache=%s keys=%d std=%g" % (prof, kind, n, std), file=sys.stderr, flush=True)
    write_results(rows, out, dict(profiles=PROFILES[1:], kv_heads_simulated=heads, sampled_rows=64,
                                  not_run_key_counts=[262144], metrics="as the base sweep"))
    return rows


def dump_run(path, visits, out, quiet=False):
    man = load_dump(path)
    rows = []
    for v in visits:
        d = dump_visit(man, v)
        n = man["n_pos"]
        R = d["q"].shape[0]
        for kind in ("fp8", "nvfp4"):
            outs = {name: np.zeros((R, HEADS, HEAD_DIM), dtype=F32) for name, _ in VARIANTS}
            ref_a = np.zeros((R, HEADS, HEAD_DIM), dtype=F32)
            ref_b = np.zeros((R, HEADS, HEAD_DIM), dtype=F32)
            for g in range(KV_HEADS):
                hs = slice(g * GROUP, (g + 1) * GROUP)
                cache = build_cache(kind, d["k"][:, g], d["v"][:, g])
                q = d["q"][:, hs].reshape(-1, HEAD_DIM)
                qr = hadamard(q) if cache.rot else q
                pos = np.repeat(d["pos"], GROUP)
                r = d["r"][:, hs].reshape(-1, REL)
                sink = d["sink"][:, hs].reshape(-1)
                ref_a[:, hs] = attn_ref(qr, pos, r, d["table"], sink, cache.K16, cache.V16, n).reshape(R, GROUP, HEAD_DIM)
                ref_b[:, hs] = attn_ref(q, pos, r, d["table"], sink, d["k"][:, g], d["v"][:, g], n).reshape(R, GROUP, HEAD_DIM)
                for name, opt in VARIANTS:
                    if opt["qk"] == "fp4qk" and kind != "nvfp4":
                        continue
                    outs[name][:, hs] = attn_fp8_emulated(qr, pos, r, d["table"], sink, cache, n, **opt).reshape(R, GROUP, HEAD_DIM)
            for name, opt in VARIANTS:
                if opt["qk"] == "fp4qk" and kind != "nvfp4":
                    continue
                row = dict(cache=kind, n_keys=n, std="visit%d" % v, rows=R, variant=name)
                for tag, ref in (("a", ref_a), ("b", ref_b)):
                    for key, val in metrics(outs[name], ref).items():
                        row["%s_%s" % (key, tag)] = val
                rows.append(row)
    if out:
        write_results(rows, out, dict(data="dump", path=path))
    if not quiet:
        for r in rows:
            print(json.dumps(fmt_row(r)))
    return rows


# ---------------------------------------------------------------- selftest
def _check(cond, msg):
    if not cond:
        raise AssertionError(msg)


def fragment_pv(p, v):
    """P [16,32] and V [32,8] (E4M3 values) through the m16n8k32 register layout of Qwen mma.cuh:39-41 with V^T keys permuted
    {2tq, 2tq+1, 8+2tq, 9+2tq, +16}: A regs are built from the S accumulator layout (key 8*nt + 2*tq + e), B regs from V^T,
    the MMA reads them back through the A/B layout. Returns C [16,8] float32."""
    def perm(tq):
        return [2 * tq, 2 * tq + 1, 8 + 2 * tq, 9 + 2 * tq]
    a_regs = np.zeros((32, 4, 4), dtype=F32)   # [lane][reg][byte]
    b_regs = np.zeros((32, 2, 4), dtype=F32)
    for lane in range(32):
        g, tq = lane // 4, lane % 4
        for i, key in enumerate(perm(tq)):
            a_regs[lane, 0, i] = p[g, key]
            a_regs[lane, 1, i] = p[g + 8, key]
            a_regs[lane, 2, i] = p[g, key + 16]
            a_regs[lane, 3, i] = p[g + 8, key + 16]
            b_regs[lane, 0, i] = v[key, g]
            b_regs[lane, 1, i] = v[key + 16, g]
    # the MMA: A a[0] = row g, k 4tq..4tq+3; a[1] = row g+8; a[2], a[3] the same at k+16; B b[0] = k 4tq..+3 of col g, b[1] = k+16
    A = np.zeros((16, 32), dtype=F32)
    B = np.zeros((32, 8), dtype=F32)
    for lane in range(32):
        g, tq = lane // 4, lane % 4
        for i in range(4):
            A[g, 4 * tq + i] = a_regs[lane, 0, i]
            A[g + 8, 4 * tq + i] = a_regs[lane, 1, i]
            A[g, 16 + 4 * tq + i] = a_regs[lane, 2, i]
            A[g + 8, 16 + 4 * tq + i] = a_regs[lane, 3, i]
            B[4 * tq + i, g] = b_regs[lane, 0, i]
            B[16 + 4 * tq + i, g] = b_regs[lane, 1, i]
    return (A.astype(F64) @ B.astype(F64)).astype(F32)


def selftest():
    # E4M3
    _check(e4m3_round(448.0) == 448 and e4m3_round(1e9) == 448 and e4m3_round(-1e9) == -448, "e4m3 saturation")
    _check(e4m3_round(2.0 ** -9) == 2.0 ** -9 and e4m3_round(2.0 ** -10) == 0.0, "e4m3 subnormal tie to even (0)")
    _check(e4m3_round(1.5 * 2.0 ** -9) == 2.0 ** -8, "e4m3 subnormal tie 1.5 steps -> 2 steps (even)")
    _check(e4m3_round(0.75 * 2.0 ** -9) == 2.0 ** -9, "e4m3 below half step rounds up above tie")
    _check(e4m3_round(1.0625) == 1.0 and e4m3_round(1.1875) == 1.25, "e4m3 ties to even at 1.0625 / 1.1875")
    _check(e4m3_round(452.0) == 448 and e4m3_round(463.9) == 448, "e4m3 above 448 saturates")
    _check(e4m3_round(0.0) == 0 and e4m3_round(-0.0) == 0, "e4m3 zero")
    pos_vals = sorted({(m / 8.0) * 2.0 ** -6 if e == 0 else (1 + m / 8.0) * 2.0 ** (e - 7) for e in range(16) for m in range(8)
                       if not (e == 15 and m == 7)} - {0.0})
    _check(len(pos_vals) == 126 and pos_vals[-1] == 448 and pos_vals[0] == 2.0 ** -9, "e4m3 value table")
    _check(np.array_equal(e4m3_round(pos_vals), np.array(pos_vals, dtype=F32)), "e4m3 representable values are fixed points")
    mids = (np.array(pos_vals[:-1]) + np.array(pos_vals[1:])) / 2
    lo, hi = np.array(pos_vals[:-1]), np.array(pos_vals[1:])
    got = e4m3_round(mids).astype(F64)
    codes_lo = np.rint(lo / np.ldexp(1.0, np.maximum(np.frexp(lo)[1] - 1, -6) - 3))
    _check(np.all(got == np.where(codes_lo % 2 == 0, lo, hi)), "e4m3 midpoints tie to the even mantissa")
    # E2M1
    for x, want in [(0.25, 0.0), (0.26, 0.5), (0.75, 1.0), (1.25, 1.0), (1.75, 2.0), (2.5, 2.0), (3.5, 4.0), (5.0, 4.0),
                    (5.01, 6.0), (7.0, 6.0), (-0.75, -1.0), (-2.5, -2.0)]:
        _check(e2m1_round(x) == want, "e2m1 %g -> %g got %g" % (x, want, e2m1_round(x)))
    # NVFP4 round trip: representable rows are reproduced, all-zero row stays finite, error bounded
    rng = np.random.default_rng(1)
    codes = E2M1_VALUES[rng.integers(0, 8, (4, 8, 16))] * rng.choice([-1, 1], (4, 8, 16))
    sc = e4m3_round(rng.uniform(0.01, 3.0, (4, 8, 1)))
    codes[..., 0] = 6.0
    row = (codes * sc).reshape(4, 128).astype(F32)
    _check(np.array_equal(nvfp4_quant(row), row), "nvfp4 round trip of representable rows")
    _check(np.all(nvfp4_quant(np.zeros((2, 128), F32)) == 0), "nvfp4 zero row")
    x = rng.standard_normal((64, 128)).astype(F32)
    err = np.linalg.norm(nvfp4_quant(x) - x) / np.linalg.norm(x)
    _check(0.02 < err < 0.15, "nvfp4 relative error plausible %g" % err)
    # Hadamard
    h = hadamard_matrix()
    _check(np.abs(h @ h - np.eye(128)).max() < 1e-12, "hadamard involution")
    _check(np.abs(hadamard(hadamard(x)) - x).max() < 1e-5, "hadamard f32 involution")
    # emulated == fp64 reference when Q, K, V are E4M3 and P rounding is off
    n_keys, nr = 400, 40
    rng = np.random.default_rng(7)
    q = e4m3_round(rng.standard_normal((nr, 128)) * 0.5)
    q[:, 0] = 448.0 * rng.choice([-1, 1], nr)          # row amax 448: the per-row Q scale is exactly 1
    class C: pass
    c = C()
    c.K8 = e4m3_round(rng.standard_normal((n_keys, 128)) * 0.02)
    c.V8 = e4m3_round(rng.standard_normal((n_keys, 128)))
    c.K8_64, c.V8_64, c.K4_64 = c.K8.astype(F64), c.V8.astype(F64), None
    pos = rng.integers(0, n_keys, nr)
    pos[0], pos[1] = 0, n_keys - 1
    r = rng.normal(0, 0.3, (nr, REL)).astype(F32)
    table = rng.normal(0, 0.3, (REL, EXTENT)).astype(F32)
    sink = rng.normal(0, 1, nr).astype(F32)
    ref = attn_ref(q, pos, r, table, sink, c.K8, c.V8, n_keys)
    emu = attn_fp8_emulated(q, pos, r, table, sink, c, n_keys, p_round=False)
    rel = np.linalg.norm(emu.astype(F64) - ref) / np.linalg.norm(ref)
    _check(rel < 1e-6, "emulated vs fp64 with P rounding off: %g" % rel)
    rel_r = np.linalg.norm(attn_fp8_emulated(q, pos, r, table, sink, c, n_keys).astype(F64) - ref) / np.linalg.norm(ref)
    _check(1e-4 < rel_r < 0.1, "P rounding gives a plausible error %g" % rel_r)
    print("emulated vs fp64: %.2e (P off), %.2e (P rounded)" % (rel, rel_r))
    # chunk invariance: identical bits for the same rows in other chunk splits (and with a different tile loop length)
    full = attn_fp8_emulated(q, pos, r, table, sink, c, n_keys)
    for cuts in ([0, 17, 40], [0, 1, 2, 40], [0, 40]):
        parts = [attn_fp8_emulated(q[a:b], pos[a:b], r[a:b], table, sink[a:b], c, n_keys) for a, b in zip(cuts, cuts[1:])]
        _check(np.array_equal(np.concatenate(parts).view(np.uint32), full.view(np.uint32)), "chunk invariance %s" % cuts)
    order = rng.permutation(nr)
    perm_out = attn_fp8_emulated(q[order], pos[order], r[order], table, sink[order], c, n_keys)
    _check(np.array_equal(perm_out.view(np.uint32), full[order].view(np.uint32)), "row order invariance")
    print("chunk invariance: bit-identical")
    # q modes and fp4qk run and stay close on a small synthetic case
    case = synth_case(512, 16, 3.0)
    k, v = synth_kv(case, 0)
    cache = build_cache("nvfp4", k, v)
    qq, pp, rr, ss = case_inputs(case, 0, True)
    rf = attn_ref(qq, pp, rr, case["table"], ss, cache.K16, cache.V16, 512)
    for name, opt in VARIANTS:
        e = metrics(attn_fp8_emulated(qq, pp, rr, case["table"], ss, cache, 512, **opt), rf)["rel_l2"]
        _check(e < (0.6 if name == "fp4qk" else 0.2), "variant %s rel_l2 %g" % (name, e))
    # fragment-layout emulator
    rng = np.random.default_rng(3)
    for _ in range(20):
        p = e4m3_round(rng.uniform(0, 448, (16, 32)) * (rng.random((16, 32)) < 0.7))
        v = e4m3_round(rng.standard_normal((32, 8)) * 3)
        _check(np.array_equal(fragment_pv(p, v).view(np.uint32), (p.astype(F64) @ v.astype(F64)).astype(F32).view(np.uint32)),
               "fragment PV differs from P @ V")
    # the test must be able to fail: V^T without the key permutation is wrong
    def unpermuted(p, v):
        a = np.zeros((16, 32), F32)
        for lane in range(32):
            g, tq = lane // 4, lane % 4
            for i, key in enumerate([2 * tq, 2 * tq + 1, 8 + 2 * tq, 9 + 2 * tq]):
                a[g, 4 * tq + i] = p[g, key]
                a[g + 8, 4 * tq + i] = p[g + 8, key]
                a[g, 16 + 4 * tq + i] = p[g, key + 16]
                a[g + 8, 16 + 4 * tq + i] = p[g + 8, key + 16]
        return (a.astype(F64) @ v.astype(F64)).astype(F32)   # V rows in natural order
    _check(not np.array_equal(unpermuted(p, v), (p.astype(F64) @ v.astype(F64)).astype(F32)), "layout test detects a missing permutation")
    print("layout: pv permutation ok")
    # dump loader round trip on a tiny synthetic dump
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        n, nq = 96, 4
        qpos = list(range(n - nq, n))
        man = dict(n_pos=n, n_visits=1, kv_heads=8, head_dim=128, heads=24, rel=16, extent=1024, scale=float(SCALE), qpos=qpos,
                   visits=[dict(visit=0, layer=0, full=True)])
        with open(os.path.join(td, "manifest.json"), "w") as f:
            json.dump(man, f)
        rng = np.random.default_rng(5)
        for nm, shp, dt in [("k.f16", (n, 8, 128), "<f2"), ("v.f16", (n, 8, 128), "<f2"), ("q.f16", (nq, 24, 128), "<f2"),
                            ("r.f32", (nq, 24, 16), "<f4"), ("sink.f32", (nq, 24), "<f4"), ("table.f32", (16, 1024), "<f4")]:
            (rng.standard_normal(shp) * 0.5).astype(dt).tofile(os.path.join(td, "visit0_" + nm))
        rows = dump_run(td, [0], None, quiet=True)
        _check(len(rows) == 7, "dump loader produced %d rows" % len(rows))
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--sweep-extra", action="store_true", help="vmean and sink profiles (4096 and 32768 keys) into --out")
    ap.add_argument("--dump", metavar="DIR")
    ap.add_argument("--table", metavar="DIR", help="print the summary.csv in DIR as a markdown table")
    ap.add_argument("--visits", default="0")
    ap.add_argument("--out", metavar="DIR")
    ap.add_argument("--max-keys", type=int, default=262144, help="sweep key counts above this are reported as not run")
    ap.add_argument("--heads", type=int, default=KV_HEADS, help="KV heads simulated per case (default all 8)")
    ap.add_argument("--q-mode", choices=["row", "ue8m0x32"], default="row", help="with --dump: run only this variant (non-default values)")
    ap.add_argument("--l-mode", choices=["rounded", "unrounded"], default="rounded")
    ap.add_argument("--qk", choices=["fp8", "fp4qk"], default="fp8")
    a = ap.parse_args()
    if a.dump and (a.q_mode, a.l_mode, a.qk) != ("row", "rounded", "fp8"):
        VARIANTS[:] = [("custom", dict(q_mode=a.q_mode, l_mode=a.l_mode, qk=a.qk))]
    if a.selftest:
        selftest()
    elif a.sweep:
        if not a.out:
            ap.error("--sweep needs --out")
        sweep(a.out, a.max_keys, a.heads)
    elif a.sweep_extra:
        if not a.out:
            ap.error("--sweep-extra needs --out")
        sweep_extra(a.out, a.heads)
    elif a.table:
        print(markdown_table(a.table))
    elif a.dump:
        dump_run(a.dump, [int(x) for x in a.visits.split(",")], a.out)
    else:
        ap.print_help()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
