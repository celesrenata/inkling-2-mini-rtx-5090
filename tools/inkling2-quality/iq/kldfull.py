"""Exact full-vocabulary KLD from the engine's whole binary rows (`score_top` 0), streamed row by row.
A binary row is int64 pos, int32 target, then n_vocab float32 log probabilities (12 + 4 * n_vocab bytes, 800,244 B at
n_vocab 200,058). Two files are read in lockstep, a few rows at a time, so memory stays near 2 x chunk x row size.
Per row, in float64: lp = x - logsumexp(x) (the engine writes lg - lse in float32; this renormalises exactly),
  KL(a || b)   = sum_i p_i (lp_a_i - lp_b_i), p = exp(lp_a)                      exact, full vocabulary
  KL_coarse    = sum_{i in S} p_i log(p_i / q_i) + p_R log(p_R / q_R)             lower bound on KL(a || b)
with S = the K (256) likeliest ids of the reference a, p_R = 1 - sum_S p, q_R = 1 - sum_S q. Both distributions are
merged by the same partition {S singletons, rest}; the log-sum inequality (data processing) gives KL_coarse <= KL.
`legacy` is the old top-K estimator (iq.tests.kld.row_kld) fed with the top 256 of the same rows, kept for the
transition. Needs numpy (the Basalt python env has it). Row metrics: exact KL, coarse KL, legacy KL, top-1 equal,
delta NLL on the target (b minus a)."""
from __future__ import annotations
import json
import math
import os
from . import engine
COARSE_K = 256
HEADER = 12
ESTIMATORS = ("exact", "coarse", "legacy")
def _np():
    try:
        import numpy as np
    except ImportError as e:
        raise engine.EngineError("exact KLD needs numpy (use the Basalt python env, see "
                                 "docs/kld-ground-truth-run-plan.md)") from e
    return np
def row_bytes(n_vocab: int) -> int:
    return HEADER + 4 * n_vocab
# ------------------------------------------------------------------ reading
def read_rows(path: str, n_vocab: int = engine.N_VOCAB, offset: int = 0, n_rows: int | None = None, chunk: int = 8):
    """Yield (pos, target, lp) per row; lp is a float32 view into a reused buffer, valid until the next
    iteration step of the chunk boundary (consume it before pulling the next row). Reads `chunk` rows at a time,
    from byte `offset`; `n_rows` None means to the end of the file (which must hold whole rows)."""
    np = _np()
    rb = row_bytes(n_vocab)
    size = os.path.getsize(path)
    avail = (size - offset) // rb
    if n_rows is None:
        if (size - offset) % rb:
            raise ValueError(f"{path}: {size - offset} bytes from offset {offset} is not a whole number of "
                             f"{rb}-byte rows (wrong n_vocab?)")
        n_rows = avail
    if n_rows > avail:
        raise ValueError(f"{path}: {n_rows} rows requested from offset {offset}, file holds {avail}")
    buf = bytearray(rb * chunk)
    left = n_rows
    with open(path, "rb") as f:
        f.seek(offset)
        while left > 0:
            k = min(chunk, left)
            mv = memoryview(buf)[:rb * k]
            if f.readinto(mv) != rb * k:
                raise ValueError(f"{path}: short read")
            for i in range(k):
                rec = mv[i * rb:(i + 1) * rb]
                yield (int.from_bytes(rec[:8], "little", signed=True), int.from_bytes(rec[8:12], "little", signed=True),
                       np.frombuffer(rec, dtype="<f4", offset=HEADER))
            left -= k
def write_rows(path: str, rows, n_vocab: int, append: bool = False) -> None:
    """rows: iterable of (pos, target, sequence of n_vocab floats). Used by the selftests and the fake engine."""
    np = _np()
    with open(path, "ab" if append else "wb") as f:
        for pos, tgt, lp in rows:
            a = np.asarray(lp, dtype="<f4")
            if a.shape != (n_vocab,):
                raise ValueError("row has the wrong length")
            f.write(int(pos).to_bytes(8, "little", signed=True) + int(tgt).to_bytes(4, "little", signed=True))
            f.write(a.tobytes())
# ------------------------------------------------------------------ one row
def log_softmax64(x):
    """x - logsumexp(x) in float64. Entries of -inf stay -inf; a NaN or an all -inf row raises."""
    np = _np()
    x = np.asarray(x, dtype=np.float64)
    m = float(x.max())
    if not math.isfinite(m):
        raise ValueError("row has no finite log probability (NaN or all -inf)")
    if np.isnan(x).any():
        raise ValueError("row holds NaN")
    with np.errstate(over="ignore"):
        return x - (m + math.log(float(np.exp(x - m).sum())))
def _kl_terms(la, lb):
    """sum p (la - lb) over p > 0; +inf when b gives zero mass where a does not."""
    np = _np()
    p = np.exp(la)
    live = p > 0
    with np.errstate(invalid="ignore"):
        d = la[live] - lb[live]
    return float((p[live] * d).sum())
def row_exact(la, lb) -> float:
    """Exact KL(a || b) from two float64 normalised log rows."""
    return _kl_terms(la, lb)
def coarse_set(la, k: int = COARSE_K):
    """Indices of the k likeliest ids of the reference row (boundary ties arbitrary; the bound holds for any set)."""
    np = _np()
    if k >= la.shape[0]:
        return np.arange(la.shape[0])
    return np.argpartition(la, -k)[-k:]
def row_coarse(la, lb, k: int = COARSE_K) -> float:
    """KL of the two rows coarsened by {reference's top-k singletons, everything else}. <= row_exact(la, lb)."""
    np = _np()
    idx = coarse_set(la, k)
    pa, pb = np.exp(la), np.exp(lb)
    ps, qs = pa[idx], pb[idx]
    live = ps > 0
    with np.errstate(invalid="ignore"):
        kl = float((ps[live] * (la[idx][live] - lb[idx][live])).sum())
    p_rest = max(0.0, float(pa.sum()) - float(ps.sum()))
    q_rest = max(0.0, float(pb.sum()) - float(qs.sum()))
    if p_rest > 0.0:
        kl += math.inf if q_rest <= 0.0 else p_rest * math.log(p_rest / q_rest)
    return kl
def legacy_row(pos: int, target: int, lp, k: int = COARSE_K) -> engine.Row:
    """The text-row view of a full row: its k likeliest ids (ties to the lower id), as `score_top=k` would write."""
    np = _np()
    lp = np.asarray(lp)
    kk = min(k, lp.shape[0])
    thr = np.partition(lp, -kk)[-kk]
    cand = np.nonzero(lp >= thr)[0]  # ids ascending, so a stable sort on -lp breaks ties to the lower id
    order = cand[np.argsort(-lp[cand].astype(np.float64), kind="stable")][:kk]
    return engine.Row(pos, target, float(lp[target]), 0.0, {int(i): float(lp[i]) for i in order})
def row_metrics(pos: int, target: int, lpa, lpb, estimators=ESTIMATORS, k: int = COARSE_K) -> dict:
    """All requested estimators for one row pair, plus top-1 agreement and delta NLL (b - a)."""
    np = _np()
    la, lb = log_softmax64(lpa), log_softmax64(lpb)
    out = {"top1": 1.0 if int(np.argmax(la)) == int(np.argmax(lb)) else 0.0,
           "dnll": float(la[target] - lb[target])}
    if "exact" in estimators:
        out["exact"] = row_exact(la, lb)
    if "coarse" in estimators:
        out["coarse"] = row_coarse(la, lb, k)
    if "legacy" in estimators:
        from .tests import kld as oldkld
        out["legacy"] = oldkld.row_kld(legacy_row(pos, target, np.asarray(lpa), k),
                                      legacy_row(pos, target, np.asarray(lpb), k))[0]
    return out
# ------------------------------------------------------------------ two files
def compare_rows_files(ref_path: str, test_path: str, n_vocab: int = engine.N_VOCAB, ref_offset: int = 0,
                       test_offset: int = 0, n_rows: int | None = None, estimators=ESTIMATORS, ids: list[int] | None = None,
                       first: int | None = None, k: int = COARSE_K, chunk: int = 8) -> dict:
    """Stream both files in lockstep. Returns per-row lists {"exact": [...], "coarse": [...], "legacy": [...],
    "top1": [...], "dnll": [...], "pos": [...]}. Rows must agree on pos and target. With `ids`, the first row
    decides whether pos is the source position (target == ids[pos + 1], shift 1) or the target index (shift 0), as
    iq.engine.pos_shift does, and every row is checked against the stream; with `first` too, row i must have
    pos == first + i + (1 - shift)."""
    if n_rows is None and ref_offset == 0 and test_offset == 0:
        n_rows = (os.path.getsize(ref_path) // row_bytes(n_vocab))
    if n_rows is None:
        raise ValueError("n_rows is required with offsets")
    out = {e: [] for e in estimators}
    out.update({"top1": [], "dnll": [], "pos": []})
    shift = None
    ra = read_rows(ref_path, n_vocab, ref_offset, n_rows, chunk)
    rb = read_rows(test_path, n_vocab, test_offset, n_rows, chunk)
    for i, ((pa, ta, la), (pb, tb, lb)) in enumerate(zip(ra, rb)):
        if (pa, ta) != (pb, tb):
            raise ValueError(f"rows not aligned at row {i}: ({pa}, {ta}) vs ({pb}, {tb})")
        if ids is not None:
            if shift is None:
                shift = 1 if pa + 1 < len(ids) and ids[pa + 1] == ta else 0 if ids[pa] == ta else None
                if shift is None:
                    raise ValueError("cannot align engine pos/target with the stream tokens")
            if first is not None and pa != first + i + (1 - shift):
                raise ValueError(f"row {i}: pos {pa}, expected {first + i + (1 - shift)}")
            if pa + shift >= len(ids) or ids[pa + shift] != ta:
                raise ValueError(f"row {i}: target {ta} differs from the stream at pos {pa}")
        m = row_metrics(pa, ta, la, lb, estimators, k)
        for key in out:
            if key == "pos":
                out["pos"].append(pa)
            else:
                out[key].append(m[key])
    if len(out["pos"]) != n_rows:
        raise ValueError(f"expected {n_rows} rows, read {len(out['pos'])}")
    return out
# ------------------------------------------------------------------ bootstrap clustered by stream
def _blocks(v: list[float], block: int) -> list[tuple[float, int]]:
    return [(sum(v[i:i + block]), len(v[i:i + block])) for i in range(0, len(v), block)]
def cluster_bootstrap(num: list[list[float]], den: list[list[float]] | None = None, block: int = 64,
                      reps: int = 10_000, seed: int = 20261129) -> dict:
    """Two-stage bootstrap over rows clustered by stream. `num` holds one list of row values per stream. Each
    replicate draws streams with replacement, then, inside each drawn stream, `block`-row blocks with replacement
    (rows of one stream are correlated). Statistic: mean(num) pooled over rows; with `den` (same streams, same
    row order) the ratio mean(num) / mean(den) using the same draws. Returns point, 95% interval (2.5/97.5),
    one-sided upper95 and the per-stream means. With few streams (3) the interval is rough: read the per-stream values."""
    import random
    if not num or any(not s for s in num):
        return {"n_streams": len(num), "point": float("nan"), "lo": float("nan"), "hi": float("nan"),
                "upper95": float("nan"), "per_stream": []}
    if den is not None and (len(den) != len(num) or any(len(a) != len(b) for a, b in zip(num, den))):
        raise ValueError("num and den must have the same streams and rows")
    bn = [_blocks(s, block) for s in num]
    bd = [_blocks(s, block) for s in den] if den is not None else None
    def stat(sn, nn, sd=0.0, nd=0):
        if bd is None:
            return sn / nn
        return float("inf") if sd == 0.0 else (sn / nn) / (sd / nd)
    tn, cn = sum(x for s in bn for x, _ in s), sum(c for s in bn for _, c in s)
    td, cd = (sum(x for s in bd for x, _ in s), sum(c for s in bd for _, c in s)) if bd else (0.0, 0)
    point = stat(tn, cn, td, cd)
    rnd = random.Random(seed)
    k = len(bn)
    dist = []
    for _ in range(reps):
        sn = nn = sd = nd = 0
        for _ in range(k):
            j = rnd.randrange(k)
            m = len(bn[j])
            for _ in range(m):
                b = rnd.randrange(m)
                sn += bn[j][b][0]
                nn += bn[j][b][1]
                if bd is not None:
                    sd += bd[j][b][0]
                    nd += bd[j][b][1]
        dist.append(stat(sn, nn, sd, nd))
    dist.sort()
    def pct(q):
        x = q * (len(dist) - 1)
        lo = int(math.floor(x))
        hi = min(lo + 1, len(dist) - 1)
        return dist[lo] + (dist[hi] - dist[lo]) * (x - lo)
    per = [sum(s) / len(s) for s in num] if bd is None else [
        (sum(a) / len(a)) / (sum(b) / len(b)) if sum(b) else float("inf") for a, b in zip(num, den)]
    return {"n_streams": k, "n_rows": cn, "point": point, "lo": pct(0.025), "hi": pct(0.975), "upper95": pct(0.95),
            "per_stream": per}
# ------------------------------------------------------------------ disk
def remove_rows(path: str) -> int:
    """Delete a rows file (cleanup option). Returns the bytes freed (0 if it was already gone)."""
    try:
        n = os.path.getsize(path)
        os.remove(path)
        return n
    except FileNotFoundError:
        return 0
def free_bytes(path: str) -> int:
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize
def dump_json(obj, path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, default=str)
    os.replace(tmp, path)
