#!/usr/bin/env python3
"""Quantizers for the offline KV-cache format sweep of Inkling 2 Mini (CPU only, numpy, no CUDA).
Imports nvfp4_eval as ne (not edited). Every quantizer is a named object with exact byte accounting; the evaluator
(kv_sweep.py) consumes `parse_format(name)` / `all_formats()`.

Format name grammar:   <kspec>/<vspec>|<rot>        e.g.  f6/f6|r128   i5s16e/i4s16e|r128   g32b4s/fp16|r0
  rot            r0 | r128 (key rotation, ne.rotate; V is never rotated)
  row spec       base ('+' mod)* ['@cal-all' | '@cal-even']
    base         fp16 | fp8 | legacy | mse | f6 (NVFP4: E2M1 codes + E4M3 scale per 16)
                 i<bits><s|a><16|32><e|h>   integer, symmetric/asymmetric, block 16/32, scale (and offset) E4M3 or fp16
                 fp6e3m2 | fp6e2m3          FP6 with E4M3 block scale per 16
                 lm4 | lm5 | lm6            Lloyd-Max codebook on block-normalised values, E4M3 scale per 16
    mods (order) qw (query-weighted scale search, base mse only, needs @cal)
                 gain | gainq (needs @cal) | vgain   per-row fp16 gain on the dequantized row (gain/vgain: same formula)
                 ctr          per-visit per-head per-channel mean removed before quantizing, restored after
  group spec     g<G>b<bits><s|a>   KIVI-style per-channel token-group keys (G in 16,32,64,128), K only

Operating domain: all quantizers take float32 [n,8,128] already in the stored (rotated) domain. Rotation is done by KVFormat.
Context dict `ctx`: 'w' [8,128] query second moment in the stored domain (calib_weights), 'pos0' absolute position of x[0]
(Lloyd-Max parity), per-format state written by `prepare(x_visit, ctx)` (Lloyd-Max codebooks, centering means).

Bytes (per kv head per position, from the layout): row_bytes = codes + per-row metadata (exact). pad_bytes = padding in the shipped
layout (NVFP4: 8, so shipped_bytes 80). `meta_fits_8B` = per-row metadata <= 8 B (the NVFP4 scale bytes); `fits_80B` = row_bytes <= 80.
GroupQ: bytes/pos = bits*128/8 + scale_bytes*128/G, plus an fp16 open-group buffer of G*256 B per kv head per visit (open_buffer_bytes);
its scales live in a separate store, so meta_fits_8B is False. fixed_visit_bytes = per-visit state over all 8 kv heads
(centering means 8*256 B; one Lloyd-Max codebook 2^bits*2 B per visit, shared by heads; cross-fit codebooks are an evaluation device).

RoPE: Inkling's main model has no RoPE (docs/model-contract.md:42,107: HF text_config has no rope key, no rotary/inv_freq tensor;
'rope'/'rotary' occur in the Basalt kernels only in dspark.cu and dflash2.cu, the drafter, not in prep.cuh/attn.cu), so cached keys
carry no position rotation and per-channel statistics over tokens are stationary.

Run:   kv_sweep_quant.py --selftest | --list
"""
import argparse
import re
import sys
import numpy as np
import nvfp4_eval as ne

F32 = np.float32
H = ne.HEAD_DIM
KVH = ne.KV_HEADS
_TINY16 = F32(2.0 ** -24)

# ---------------------------------------------------------------------------------------------------------------------
# Scale / offset encodings (rounded so the range is always covered)
# ---------------------------------------------------------------------------------------------------------------------
_SV = np.concatenate([-ne.E4_VALS32[:0:-1], ne.E4_VALS32])  # all signed E4M3 values, ascending, one zero


def e4m3_ceil_pos(a):
    """Smallest positive E4M3 value >= a (saturates at 448, floor 2^-9)."""
    a = np.asarray(a, dtype=F32)
    i = np.clip(np.searchsorted(ne.E4_VALS32, a, side="left"), 1, len(ne.E4_VALS32) - 1)
    return ne.E4_VALS32[i]


def e4m3_floor(v):
    """Largest signed E4M3 value <= v."""
    v = np.asarray(v, dtype=F32)
    return _SV[np.clip(np.searchsorted(_SV, v, side="right") - 1, 0, len(_SV) - 1)]


def fp16_ceil_pos(a):
    a = np.asarray(a, dtype=F32)
    h = a.astype(np.float16)
    h = np.where(h.astype(F32) < a, np.nextafter(h, np.float16(np.inf)), h)
    return np.maximum(h.astype(F32), _TINY16)


def fp16_floor(v):
    v = np.asarray(v, dtype=F32)
    h = v.astype(np.float16)
    h = np.where(h.astype(F32) > v, np.nextafter(h, np.float16(-np.inf)), h)
    return h.astype(F32)


def _enc_scale(s, enc):
    return e4m3_ceil_pos(s) if enc == "e" else fp16_ceil_pos(s)


def _enc_off(o, enc):
    return e4m3_floor(o) if enc == "e" else fp16_floor(o)


# ---------------------------------------------------------------------------------------------------------------------
# Block quantizers on float32 [N,B] (return dq)
# ---------------------------------------------------------------------------------------------------------------------
def int_blocks(xb, bits, asym, enc):
    xb = xb.astype(F32)
    if not asym:
        qmax = 2 ** (bits - 1) - 1
        s = _enc_scale(np.abs(xb).max(axis=1) / F32(qmax), enc)[:, None]
        return (np.clip(np.rint(xb / s), -qmax, qmax) * s).astype(F32)
    qmax = 2 ** bits - 1
    lo = _enc_off(xb.min(axis=1), enc)
    s = _enc_scale((xb.max(axis=1) - lo) / F32(qmax), enc)[:, None]
    lo = lo[:, None]
    return (lo + np.clip(np.rint((xb - lo) / s), 0, qmax) * s).astype(F32)


def fp_values(ebits, mbits, bias):
    """Non-negative magnitudes (ascending, zero first) of a sign+ebits+mbits minifloat with subnormals and no inf/NaN."""
    vals = []
    for e in range(2 ** ebits):
        for m in range(2 ** mbits):
            vals.append(m / 2 ** mbits * 2.0 ** (1 - bias) if e == 0 else (1 + m / 2 ** mbits) * 2.0 ** (e - bias))
    return np.array(sorted(set(vals)), dtype=np.float64)


FP6_E3M2 = fp_values(3, 2, 3)
FP6_E2M3 = fp_values(2, 3, 1)


def _e4_scale_nearest(a):
    return ne.E4_VALS32[np.clip(ne.e4m3_encode_mag(a), 1, 126)]


def fp6_blocks(xb, mags):
    xb = xb.astype(F32)
    s = _e4_scale_nearest(np.abs(xb).max(axis=1) / F32(mags[-1]))[:, None]
    t = np.clip(xb / s, -mags[-1], mags[-1])
    mids = (mags[:-1] + mags[1:]) / 2
    q = mags[np.searchsorted(mids, np.abs(t))]
    return (np.sign(t) * q * s).astype(F32)


def _lm_normalise(xb, bits):
    m = 2 ** (bits - 1) - 1
    s = _e4_scale_nearest(np.abs(xb).max(axis=1) / F32(m))[:, None]
    return np.clip(xb / s, -m, m).astype(F32), s


def lm_uniform_levels(bits):
    m = 2 ** (bits - 1) - 1
    return np.linspace(-m, m, 2 ** bits)


def lm_fit(u, bits, iters=60, max_samples=2_000_000, seed=0):
    """1-D Lloyd-Max on normalised values u (any shape); starts from the uniform grid. Levels stored as fp16."""
    d = np.asarray(u, dtype=np.float64).ravel()
    if len(d) > max_samples:
        d = d[np.random.default_rng(seed).integers(0, len(d), max_samples)]
    lev = lm_uniform_levels(bits)
    for _ in range(iters):
        idx = np.searchsorted((lev[:-1] + lev[1:]) / 2, d)
        cnt = np.bincount(idx, minlength=len(lev))
        new = np.where(cnt > 0, np.bincount(idx, weights=d, minlength=len(lev)) / np.maximum(cnt, 1), lev)
        new = np.sort(new)
        done = np.abs(new - lev).max() < 1e-7
        lev = new
        if done:
            break
    return lev.astype(np.float16).astype(F32)


def lm_apply(u, levels):
    lev = np.asarray(levels, dtype=np.float64)
    return levels[np.searchsorted((lev[:-1] + lev[1:]) / 2, u)].astype(F32)


def qw_blocks(xb, wb):
    """Scale search among the 6 'mse' candidates of ne.search_blocks, minimising sum w (x-dq)^2 (float64)."""
    xb = xb.astype(F32)
    amax = ne._block_amax(xb)
    c0 = ne.e4m3_encode_mag(np.maximum(amax, ne.SCALE_FLOOR_DIV6) / F32(6))
    c4 = ne.e4m3_encode_mag(np.maximum(amax, ne.SCALE_FLOOR_DIV4) / F32(4))
    best_sse = best_dq = None
    for c in [c0, c0 - 1, c0 + 1, c4, c4 - 1, c4 + 1]:
        s = ne.E4_VALS32[np.clip(c, 1, 126)]
        dq = (ne.e2m1_value(ne._codes_for(xb, s)) * s[:, None]).astype(F32)
        sse = (wb.astype(np.float64) * (xb.astype(np.float64) - dq) ** 2).sum(axis=1)
        if best_sse is None:
            best_sse, best_dq = sse, dq
            continue
        take = sse < best_sse
        best_sse = np.where(take, sse, best_sse)
        best_dq = np.where(take[:, None], dq, best_dq)
    return best_dq


# ---------------------------------------------------------------------------------------------------------------------
# Row quantizer
# ---------------------------------------------------------------------------------------------------------------------
class RowQ:
    """Per-position row quantizer on float32 [n,8,128] in the stored domain."""
    kind = "row"

    def __init__(self, name, bits_codes, meta_bytes, fn, pad_bytes=0, prepare=None, fixed_visit_bytes=0, cal=None):
        self.name, self.bits_codes, self.meta_bytes, self.pad_bytes = name, bits_codes, meta_bytes, pad_bytes
        self._fn, self._prepare = fn, prepare
        self.fixed_visit_bytes, self.cal = fixed_visit_bytes, cal

    @property
    def row_bytes(self):
        return self.bits_codes / 8 + self.meta_bytes

    @property
    def shipped_bytes(self):
        return self.row_bytes + self.pad_bytes

    @property
    def meta_fits_8B(self):
        return bool(self.meta_bytes <= 8)

    @property
    def fits_80B(self):
        return bool(self.row_bytes <= 80)

    open_buffer_bytes = 0

    def bytes_per_pos_head(self):
        return self.row_bytes

    def prepare(self, x, ctx):
        if self._prepare is not None:
            self._prepare(x, ctx)

    def quant(self, x, ctx=None):
        return self._fn(np.asarray(x, dtype=F32), {} if ctx is None else ctx)


def _blocks_fn(blockfn):
    return lambda x, ctx: blockfn(x.reshape(-1, 16)).reshape(x.shape).astype(F32)


def _plain_base(base):
    if base in ("fp16", "fp8"):
        return RowQ(base, 2048 if base == "fp16" else 1024, 0, lambda x, ctx: ne.quantize_rows(base, x))
    # NVFP4: 64 B codes + 8 B scales (+ 8 B pad in the shipped 80 B row)
    return RowQ(base, 512, 8, lambda x, ctx: ne.quantize_rows(base, x), pad_bytes=8)


def _int_base(name, bits, asym, blk, enc):
    eb = 1 if enc == "e" else 2
    meta = (H // blk) * eb * (2 if asym else 1)
    return RowQ(name, bits * H, meta, lambda x, ctx: int_blocks(x.reshape(-1, blk), bits, asym, enc).reshape(x.shape))


def _fp6_base(name, mags):
    return RowQ(name, 6 * H, 8, _blocks_fn(lambda xb: fp6_blocks(xb, mags)))


def _parity(n, ctx):
    return (np.arange(n) + int(ctx.get("pos0", 0))) & 1


def _lm_base(name, bits):
    key = ("lm", name)

    def prepare(x, ctx):
        par = _parity(len(x), ctx)
        cbs = []
        for p in (0, 1):  # codebook fitted on parity p
            rows = np.nonzero(par == p)[0]
            rows = rows[np.linspace(0, len(rows) - 1, min(len(rows), 4096)).astype(int)]
            cbs.append(lm_fit(_lm_normalise(x[rows].reshape(-1, 16), bits)[0], bits))
        ctx[key] = (cbs[0], cbs[1])  # (fitted on even positions, fitted on odd positions)

    def fn(x, ctx):
        if key not in ctx:
            prepare(x, ctx)
        u, s = _lm_normalise(x.reshape(-1, 16), bits)
        par = np.repeat(_parity(len(x), ctx), KVH * (H // 16)).astype(bool)
        out = np.where(par[:, None], lm_apply(u, ctx[key][0]), lm_apply(u, ctx[key][1]))  # odd rows use even-fit book
        return (out * s).astype(F32).reshape(x.shape)

    q = RowQ(name, bits * H, 8, fn, prepare=prepare, fixed_visit_bytes=(2 ** bits) * 2)
    q.ctx_key = key
    return q


def _qw(inner, cal):
    def fn(x, ctx):
        if "w" not in ctx:
            raise KeyError("+qw needs ctx['w'] (calib_weights)")
        wb = np.broadcast_to(ctx["w"].astype(F32), x.shape).reshape(-1, 16)
        return qw_blocks(x.reshape(-1, 16), wb).reshape(x.shape)
    return RowQ(inner.name + "+qw", inner.bits_codes, inner.meta_bytes, fn, inner.pad_bytes, cal=cal)


def _gain(inner, weighted, tag, cal):
    def fn(x, ctx):
        dq = inner.quant(x, ctx).astype(np.float64)
        x64 = x.astype(np.float64)
        w = ctx["w"].astype(np.float64) if weighted else 1.0
        num, den = (w * x64 * dq).sum(-1), (w * dq * dq).sum(-1)
        g = np.where(den > 0, num / np.where(den > 0, den, 1.0), 0.0).astype(np.float16).astype(np.float64)
        return (dq * g[..., None]).astype(F32)
    q = RowQ(inner.name + "+" + tag, inner.bits_codes, inner.meta_bytes + 2, fn, max(inner.pad_bytes - 2, 0),
             prepare=inner._prepare, fixed_visit_bytes=inner.fixed_visit_bytes, cal=cal)
    if inner.pad_bytes >= 2:
        assert q.shipped_bytes == inner.shipped_bytes, "gain must cost zero extra shipped bytes"
        assert q.row_bytes <= 80 or inner.shipped_bytes > 80
    return q


def _centered(inner):
    key = ("mu", inner.name + "+ctr")

    def prepare(x, ctx):
        mu = x.astype(np.float64).mean(axis=0).astype(np.float16).astype(F32)  # [8,128], fp16 in storage
        ctx[key] = mu
        inner.prepare(x - mu, ctx)

    def fn(x, ctx):
        if key not in ctx:
            prepare(x, ctx)
        mu = ctx[key]
        return (inner.quant((x - mu).astype(F32), ctx).astype(np.float64) + mu).astype(F32)

    q = RowQ(inner.name + "+ctr", inner.bits_codes, inner.meta_bytes, fn, inner.pad_bytes, prepare=prepare,
             fixed_visit_bytes=inner.fixed_visit_bytes + KVH * H * 2, cal=inner.cal)
    q.ctx_key = key
    return q


_ROW_RE = re.compile(r"^(?:(fp16|fp8|legacy|mse|f6)|i([3-6])([sa])(16|32)([eh])|(fp6e3m2|fp6e2m3)|lm([456]))$")
_MODS = ("qw", "gain", "gainq", "vgain", "ctr")


def make_row(spec):
    base_part, _, cal = spec.partition("@cal-")
    if _ and cal not in ("all", "even"):
        raise ValueError("bad calibration set in " + spec)
    cal = cal or None
    parts = base_part.split("+")
    base, mods = parts[0], parts[1:]
    m = _ROW_RE.match(base)
    if not m:
        raise ValueError("unknown row base " + base)
    if m.group(1):
        q = _plain_base(base)
    elif m.group(2):
        q = _int_base(base, int(m.group(2)), m.group(3) == "a", int(m.group(4)), m.group(5))
    elif m.group(6):
        q = _fp6_base(base, FP6_E3M2 if base == "fp6e3m2" else FP6_E2M3)
    else:
        q = _lm_base(base, int(m.group(7)))
    order = [_MODS.index(x) for x in mods]
    if any(x not in _MODS for x in mods) or order != sorted(set(order)):
        raise ValueError("bad modifier list in " + spec)
    if sum(x in ("gain", "gainq", "vgain") for x in mods) > 1:
        raise ValueError("one gain modifier only: " + spec)
    if bool(cal) != any(x in ("qw", "gainq") for x in mods):
        raise ValueError("@cal-<set> is required exactly with +qw/+gainq: " + spec)
    for mod in mods:
        if mod == "qw":
            if base != "mse":
                raise ValueError("+qw is defined on base mse only")
            q = _qw(q, cal)
        elif mod in ("gain", "gainq", "vgain"):
            q = _gain(q, mod == "gainq", mod, cal)
        else:
            q = _centered(q)
    q.name = base_part + ("@cal-" + cal if cal else "")
    q.cal = cal
    return q


# ---------------------------------------------------------------------------------------------------------------------
# Token-group per-channel keys (KIVI style)
# ---------------------------------------------------------------------------------------------------------------------
class GroupQ:
    """Sealed aligned groups of G tokens; per kv head and channel scale (sym) or scale+offset (asym), fp16."""
    kind = "group"
    meta_fits_8B = False
    fits_80B = None
    fixed_visit_bytes = 0
    cal = None

    def __init__(self, G, bits, asym):
        assert G in (16, 32, 64, 128) and bits in (4, 5, 6)
        self.G, self.bits, self.asym = G, bits, asym
        self.name = "g%db%d%s" % (G, bits, "a" if asym else "s")
        self.scale_bytes = 4 if asym else 2

    def bytes_per_pos_head(self):
        return self.bits * H / 8 + self.scale_bytes * H / self.G

    row_bytes = property(bytes_per_pos_head)
    shipped_bytes = property(bytes_per_pos_head)

    @property
    def open_buffer_bytes(self):
        return self.G * H * 2  # fp16 tail of the open group, per kv head per visit

    def open_start(self, p):
        """First key position (inclusive) that is still fp16 for a query at position p."""
        return (p // self.G) * self.G

    def prepare(self, x, ctx):
        pass

    def quant_seq(self, x, n_valid=None):
        x = np.asarray(x, dtype=F32)
        n_valid = len(x) if n_valid is None else n_valid
        ng = n_valid // self.G
        out = x.copy()
        if ng:
            g = x[:ng * self.G].reshape(ng, self.G, KVH, H).transpose(0, 2, 3, 1).reshape(-1, self.G)
            dq = int_blocks(g, self.bits, self.asym, "h").reshape(ng, KVH, H, self.G).transpose(0, 3, 1, 2)
            out[:ng * self.G] = dq.reshape(ng * self.G, KVH, H)
        return out

    def quant(self, x, ctx=None):
        return self.quant_seq(x, None if ctx is None else ctx.get("n_valid"))


_GROUP_RE = re.compile(r"^g(16|32|64|128)b([456])([sa])$")


def make_k(spec):
    m = _GROUP_RE.match(spec)
    return GroupQ(int(m.group(1)), int(m.group(2)), m.group(3) == "a") if m else make_row(spec)


# ---------------------------------------------------------------------------------------------------------------------
# K+V format
# ---------------------------------------------------------------------------------------------------------------------
class KVFormat:
    def __init__(self, kspec, vspec, rot):
        if rot not in ("r0", "r128"):
            raise ValueError("bad rotation " + rot)
        self.kq, self.vq = make_k(kspec), make_row(vspec)
        if self.vq.cal:
            raise ValueError("V specs take no calibration set")
        self.krot, self.vrot = rot, "v0"
        self.name = "%s/%s|%s" % (self.kq.name, self.vq.name, rot)
        self.cal = self.kq.cal

    def k_bytes(self):
        return self.kq.bytes_per_pos_head()

    def v_bytes(self):
        return self.vq.bytes_per_pos_head()

    def kv_bytes(self):
        return self.k_bytes() + self.v_bytes()

    def bytes_per_pos(self, visits=8):
        return self.kv_bytes() * KVH * visits

    @property
    def meta_fits_8B(self):
        return bool(self.kq.meta_fits_8B and self.vq.meta_fits_8B)

    @property
    def fixed_visit_bytes(self):
        return self.kq.fixed_visit_bytes + self.vq.fixed_visit_bytes

    @property
    def open_buffer_bytes(self):
        return self.kq.open_buffer_bytes

    def prepare_k(self, k, ctx):
        """Fit per-visit state on the whole visit's keys (original domain); returns the rotated keys."""
        xr = ne.rotate(k, self.krot)
        self.kq.prepare(xr, ctx)
        return xr

    def quant_k(self, x, ctx=None):
        xr = ne.rotate(x, self.krot)
        return xr, self.kq.quant(xr, ctx)

    def quant_v(self, x, ctx=None):
        return self.vq.quant(np.asarray(x, dtype=F32), ctx)


def parse_format(name):
    body, bar, rot = name.rpartition("|")
    ks, slash, vs = body.partition("/")
    if not (bar and slash):
        raise ValueError("format name must be <kspec>/<vspec>|<rot>: " + name)
    f = KVFormat(ks, vs, rot)
    if f.name != name:
        raise ValueError("non-canonical name %s (canonical %s)" % (name, f.name))
    return f


def kivi_kv(kname, vname):
    """K+V KIVI combination from a key-only KIVI format name (e.g. 'g32b4s/fp16|r0') and a V row spec."""
    ks, _, rest = kname.partition("/")
    return parse_format("%s/%s|%s" % (ks, vname, rest.rpartition("|")[2]))


def calib_weights(q_rot, sel):
    """w[8,128] = mean over the 3 GQA heads and calibration query positions of rot(q)^2. sel 'all' or 'even' (even-indexed)."""
    q = np.asarray(q_rot, dtype=np.float64)[cal_indices(len(q_rot), sel)]
    return (q.reshape(len(q), KVH, ne.GROUP, H) ** 2).mean(axis=(0, 2)).astype(F32)


def cal_indices(n_q, sel):
    return np.arange(0, n_q, 2) if sel == "even" else np.arange(n_q)


def heldout_indices(n_q, sel):
    """Query indices to score for the held-out figure: the odd half for 'even', everything for 'all' (in-sample)."""
    return np.arange(1, n_q, 2) if sel == "even" else np.arange(n_q)


# ---------------------------------------------------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------------------------------------------------
ROTS = ("r0", "r128")


def baseline_formats():
    return (["fp16/fp16|r0", "fp8/fp8|r0"] + ["%s/%s|%s" % (b, b, r) for b in ("legacy", "mse", "f6") for r in ROTS])


def item_formats():
    """Items 2, 3, 7 on the NVFP4 f6/mse bases (V = same NVFP4 base, unrotated)."""
    out = []
    for r in ROTS:
        for b in ("legacy", "mse", "f6"):
            out += ["%s+gain/%s|%s" % (b, b, r), "%s+ctr/%s|%s" % (b, b, r)]
        for cal in ("all", "even"):
            out += ["f6+gainq@cal-%s/f6|%s" % (cal, r), "mse+qw@cal-%s/mse|%s" % (cal, r),
                    "mse+qw+gainq@cal-%s/mse|%s" % (cal, r)]
        out += ["f6/f6+vgain|%s" % r, "f6+gain/f6+vgain|%s" % r]
    return out


def asym_formats():
    """Item 4: K5 x {f6, i4, i3} (5 K types) and K6 x {f6, i4, i3} (7 K types), each r128 and r0 = 72 formats."""
    k5 = ["i5s16e", "i5a16e", "i5s32h", "i5a32h", "lm5"]
    k6 = ["i6s16e", "i6a16e", "i6s32h", "i6a32h", "fp6e3m2", "fp6e2m3", "lm6"]
    vs = ["f6", "i4s16e", "i3s16e"]
    return ["%s/%s|%s" % (k, v, r) for k in k5 + k6 for v in vs for r in ("r128", "r0")]


def kivi_k_only_formats():
    """Item 5 staging: 4 G x 3 bits x 2 modes x 2 rot = 48 K-only formats (V fp16)."""
    return ["g%db%d%s/fp16|%s" % (g, b, m, r) for g in (16, 32, 64, 128) for b in (4, 5, 6) for m in "sa" for r in ROTS]


def all_formats():
    return baseline_formats() + item_formats() + asym_formats() + kivi_k_only_formats()


# ---------------------------------------------------------------------------------------------------------------------
# Selftest
# ---------------------------------------------------------------------------------------------------------------------
_failed = []


def check(name, ok, detail=""):
    print("%s: %s%s" % (name, "PASS" if ok else "FAIL", (" (" + detail + ")") if detail and not ok else ""))
    if not ok:
        _failed.append(name)


def _wsse(x, dq, w):
    return (w * (x.astype(np.float64) - dq) ** 2).sum(-1)


def selftest():
    rng = np.random.default_rng(11)
    vis = ne.synthetic_visit(rng, 256, 16, ne.EXTENT)
    kraw = vis["k"].astype(F32)
    k = ne.rotate(kraw, "r128")
    w = (rng.uniform(0.2, 3.0, (KVH, H))).astype(F32)
    ctx = {"w": w}

    # (a) bytes vs explicit field-width packing
    def packed(fields):  # list of (count, bits)
        return sum(c * b for c, b in fields) / 8
    p = make_row("f6")
    check("bytes nvfp4 72 exact / 80 shipped",
          p.row_bytes == packed([(128, 4), (8, 8)]) == 72 and p.shipped_bytes == 80 and p.meta_fits_8B)
    check("bytes int5 s16 E4M3 = 88", make_row("i5s16e").row_bytes == packed([(128, 5), (8, 8)]) == 88)
    check("bytes int5 a16 E4M3 = 96 and meta_fits_8B False",
          make_row("i5a16e").row_bytes == packed([(128, 5), (16, 8)]) == 96 and not make_row("i5a16e").meta_fits_8B)
    check("bytes int5 s32 fp16 = 88", make_row("i5s32h").row_bytes == packed([(128, 5), (4, 16)]) == 88)
    check("bytes int6 s16 = 104, int4 V = 72, int3 V = 56",
          [make_row(s).row_bytes for s in ("i6s16e", "i4s16e", "i3s16e")] == [104, 72, 56])
    check("bytes fp6 = 104", make_row("fp6e3m2").row_bytes == make_row("fp6e2m3").row_bytes == packed([(128, 6), (8, 8)]) == 104)
    check("bytes lm5 = 88, codebook 64 B per visit", make_row("lm5").row_bytes == 88 and make_row("lm5").fixed_visit_bytes == 64)
    g = GroupQ(32, 4, False)
    check("bytes KIVI G32 4b sym = 72 B/pos/head, open buffer 8192 B",
          g.bytes_per_pos_head() == packed([(32 * 128, 4), (128, 16)]) / 32 == 72 and g.open_buffer_bytes == 8192)
    check("bytes fp16/fp8 = 256/128", make_row("fp16").row_bytes == 256 and make_row("fp8").row_bytes == 128)
    nd = []
    for s, bits in (("i5s16e", 5), ("i5a16e", 5), ("fp6e3m2", 6), ("lm5", 5), ("f6", 4)):
        dq = make_row(s).quant(k[:64], {})
        nd.append(max(len(np.unique(b)) for b in dq.reshape(-1, 16)) <= 2 ** bits)
    check("at most 2^bits distinct values per 16-block", all(nd))

    # (b) integer error bounds
    xb = k[:64].reshape(-1, 16)
    for enc, fac in (("h", 1.002), ("e", 1.126)):
        for bits in (3, 4, 5, 6):
            q = 2 ** (bits - 1) - 1
            err = np.abs(int_blocks(xb, bits, False, enc) - xb).max(axis=1)
            check("int%d sym %s err <= step/2" % (bits, enc), np.all(err <= np.abs(xb).max(axis=1) / q * fac / 2 + 1e-6))
            dq = int_blocks(xb, bits, True, enc)
            step = (xb.max(axis=1) - _enc_off(xb.min(axis=1), enc)) / (2 ** bits - 1)  # offset is rounded down on its grid
            ok = np.all(np.abs(dq - xb).max(axis=1) <= step * fac / 2 * 1.02 + 1e-5)
            ex = np.abs(dq.max(axis=1) - xb.max(axis=1)) <= step * fac / 2 * 1.02 + 1e-5
            check("int%d asym %s covers min/max" % (bits, enc), ok and np.all(ex))

    # (c) FP6 value sets
    check("E3M2: 31 positive values, max 28, min 0.0625", len(FP6_E3M2) == 32 and FP6_E3M2[-1] == 28 and FP6_E3M2[1] == 0.0625)
    check("E2M3: 31 positive values, max 7.5, min 0.125", len(FP6_E2M3) == 32 and FP6_E2M3[-1] == 7.5 and FP6_E2M3[1] == 0.125)
    for nm, mags in (("E3M2", FP6_E3M2), ("E2M3", FP6_E2M3)):
        dq = fp6_blocks(xb, mags)
        s = _e4_scale_nearest(np.abs(xb).max(axis=1) / F32(mags[-1]))[:, None]
        t = np.clip(xb / s, -mags[-1], mags[-1]).astype(np.float64)
        best = np.abs(np.abs(t)[..., None] - mags).min(axis=-1)
        check("FP6 %s rounding is nearest" % nm, np.all(np.abs(np.abs(t) - np.abs(dq / s)) <= best + 1e-6))

    # (d) Lloyd-Max
    for bits in (4, 5, 6):
        u = _lm_normalise(k[:128].reshape(-1, 16), bits)[0]
        lev = lm_fit(u, bits)
        sse_lm = ((lm_apply(u, lev) - u) ** 2).sum()
        sse_u = ((lm_apply(u, lm_uniform_levels(bits)) - u) ** 2).sum()
        check("lm%d SSE <= uniform grid SSE" % bits, sse_lm <= sse_u, "%g vs %g" % (sse_lm, sse_u))
    lm = make_row("lm5")
    c1 = {}
    lm.prepare(k, c1)
    k2 = k.copy()
    k2[1::2] += 5.0  # change odd positions only
    c2 = {}
    lm.prepare(k2, c2)
    check("lm cross-fit: even-fit codebook ignores odd positions", np.array_equal(c1[lm.ctx_key][0], c2[lm.ctx_key][0])
          and not np.array_equal(c1[lm.ctx_key][1], c2[lm.ctx_key][1]))
    dq = lm.quant(k, c1)
    u, s = _lm_normalise(k.reshape(-1, 16), 5)
    exp = (lm_apply(u, c1[lm.ctx_key][1]) * s).reshape(k.shape)  # even rows use the odd-fit book
    exp_odd = (lm_apply(u, c1[lm.ctx_key][0]) * s).reshape(k.shape)
    check("lm cross-fit: even rows use odd-fit book and vice versa",
          np.allclose(dq[0::2], exp[0::2]) and np.allclose(dq[1::2], exp_odd[1::2]))
    d2 = lm.quant(k[1:5], {"pos0": 1, **{lm.ctx_key: c1[lm.ctx_key]}})
    check("lm parity follows pos0", np.allclose(d2, dq[1:5]))

    # (e) gain
    base = make_row("f6")
    gq = make_row("f6+gain")
    d0, d1 = base.quant(k, ctx), gq.quant(k, ctx)
    e0, e1 = ((k - d0) ** 2).sum(-1), ((k - d1) ** 2).sum(-1)
    gk = (k.astype(np.float64) * d0).sum(-1) / np.maximum((d0.astype(np.float64) ** 2).sum(-1), 1e-30)
    check("+gain: per-row error <= without gain", np.all(e1 <= e0 * (1 + 1e-5) + 1e-9) and (e1 < e0).mean() > 0.5)
    gg = np.round(np.nanmedian(np.abs(d1) / np.maximum(np.abs(d0), 1e-30), axis=-1), 10)
    check("+gain: gains equal fp16(k.khat/khat.khat)", np.allclose(gg, gk.astype(np.float16).astype(np.float64), atol=1e-3))
    check("+gain: zero extra bytes (row 74 <= 80, shipped 80)", gq.row_bytes == 74 and gq.row_bytes <= 80 and gq.shipped_bytes == 80)

    # (f) gainq
    gw = make_row("f6+gainq@cal-all")
    d2 = gw.quant(k, ctx)
    check("+gainq: weighted error <= +gain weighted error on every row",
          np.all(_wsse(k, d2, w) <= _wsse(k, d1, w) * (1 + 1e-5) + 1e-9))

    # (g) qw
    xb, wb = k[:64].reshape(-1, 16), np.broadcast_to(w, (64, KVH, H)).reshape(-1, 16)
    dq_plain = ne.search_blocks(xb, "mse")[0]
    dq_qw = qw_blocks(xb, wb)
    sp, sq = (wb * (xb - dq_plain) ** 2).sum(1), (wb * (xb - dq_qw) ** 2).sum(1)
    check("+qw: weighted SSE <= unweighted search per block", np.all(sq <= sp * (1 + 1e-6) + 1e-12))
    one = np.ones_like(wb)
    sc = ((xb - qw_blocks(xb, one)) ** 2).sum(1)
    sn = ((xb - dq_plain) ** 2).sum(1)
    check("+qw: constant w equals unweighted search", np.all(np.abs(sc - sn) <= 1e-5 * sn + 1e-12))
    check("+qw via RowQ matches block fn", np.array_equal(make_row("mse+qw@cal-all").quant(k[:64], ctx).reshape(-1, 16), dq_qw))

    # (h) KIVI
    gk32 = GroupQ(32, 4, False)
    xs = kraw[:100].copy()
    out = gk32.quant_seq(xs)
    check("KIVI: only sealed groups quantized (tail of 4 untouched)", np.array_equal(out[96:], xs[96:]) and not np.array_equal(out[:96], xs[:96]))
    out_nv = gk32.quant_seq(xs, n_valid=70)
    check("KIVI: n_valid=70 seals 2 groups", np.array_equal(out_nv[64:], xs[64:]) and np.array_equal(out_nv[:64], out[:64]))
    xs2 = xs.copy()
    xs2[32:64] *= 3
    check("KIVI: groups are independent", np.array_equal(gk32.quant_seq(xs2)[:32], out[:32]) and np.array_equal(gk32.quant_seq(xs2)[64:96], out[64:96]))
    xc = xs.copy()
    xc[:, :, 5] = 0.0
    xc[:, :, 6] = 0.5
    ga = GroupQ(32, 4, True)
    check("KIVI: constant channels give zero error (sym 0, asym 0.5)",
          np.all(gk32.quant_seq(xc)[:96, :, 5] == 0) and np.all(ga.quant_seq(xc)[:96, :, 6] == 0.5))
    xc[:, :, 7] = 0.3
    check("KIVI: general constant channel error <= 2^-10 relative", np.abs(gk32.quant_seq(xc)[:96, :, 7] - 0.3).max() <= 0.3 * 2 ** -10 * 1.01 + 1e-6)
    check("KIVI: open_start", gk32.open_start(100) == 96 and gk32.open_start(95) == 64 and gk32.open_start(96) == 96)

    # (i) centering
    ident = make_row("fp16+ctr")
    xo = k + rng.uniform(-6, 6, (1, KVH, H)).astype(F32)
    check("Centered(identity) restores x", np.abs(ident.quant(xo, {}) - xo).max() <= 1e-5 * np.abs(xo).max())
    plain4, ctr4 = make_row("i4s16e"), make_row("i4s16e+ctr")
    nm = lambda d: ((xo - d) ** 2).sum() / (xo ** 2).sum()
    check("Centered lowers int4 NMSE on nonzero-mean keys", nm(ctr4.quant(xo, {})) < nm(plain4.quant(xo, {})))
    check("ctr fixed cost 2048 B per visit", ctr4.fixed_visit_bytes == 2048)

    # (j) names
    names = all_formats()
    ok_rt = True
    for n in names:
        try:
            ok_rt &= parse_format(n).name == n
        except Exception as e:  # noqa
            ok_rt = False
            print("  parse failed:", n, e)
    check("names unique (%d formats)" % len(names), len(set(names)) == len(names))
    check("names round-trip through parse_format", ok_rt)
    fm = [parse_format(n) for n in names]
    check("every format exposes K/V bytes and meta_fits_8B",
          all(f.k_bytes() > 0 and f.v_bytes() > 0 and isinstance(f.meta_fits_8B, bool) for f in fm))
    check("asym matrix <= 120 formats (%d)" % len(asym_formats()), len(asym_formats()) <= 120)
    check("kivi K-only count 48", len(kivi_k_only_formats()) == 48)
    kk = kivi_kv("g32b4s/fp16|r0", "f6")
    check("kivi_kv combinator", kk.name == "g32b4s/f6|r0" and kk.v_bytes() == 72)
    for bad in ("f6/f6", "mse+qw/f6|r0", "f6+gainq/f6|r0", "f6/f6@cal-all|r0", "i5s16/f6|r0", "g12b4s/f6|r0", "f6+ctr+gain/f6|r0"):
        try:
            parse_format(bad)
            check("rejects " + bad, False)
        except ValueError:
            check("rejects " + bad, True)
    cw = calib_weights(ne.rotate(vis["q"].astype(F32), "r128"), "even")
    check("calib_weights shape/positive, even/odd split", cw.shape == (KVH, H) and np.all(cw > 0)
          and list(cal_indices(5, "even")) == [0, 2, 4] and list(heldout_indices(5, "even")) == [1, 3])
    print("all checks PASS" if not _failed else "FAILED: " + ", ".join(_failed))
    return 1 if _failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--list", action="store_true", help="print every registered format with K/V bytes")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.list:
        print("name,k_bytes,v_bytes,meta_fits_8B,fixed_visit_bytes,open_buffer_bytes")
        for n in all_formats():
            f = parse_format(n)
            print("%s,%g,%g,%s,%d,%d" % (n, f.k_bytes(), f.v_bytes(), f.meta_fits_8B, f.fixed_visit_bytes, f.open_buffer_bytes))
        return 0
    ap.error("use --selftest or --list")


if __name__ == "__main__":
    sys.exit(main())
