"""Test 7: teacher-forced KLD through the engine's `score=` path (raw `--serve`, not HTTP). One token stream per
context: BOS + real code up to ctx-3072, a 1,536-token verbatim copy of a segment from 10% depth (retrieval-heavy),
then 1,536 tokens of unseen code. Prompt ids 0..FIRST are prefilled, every later position is teacher-forced through
the decode path, so the scored rows read the KV format under test at full depth. FIRST = len-3073, giving 3,072 rows:
the first 1,536 target the copy tail, the last 1,536 the unseen tail.

Always `score_top=256` (K in 1..256). `score_top 0` writes 200,058 floats per row and is never used.

Metrics for two rows files (ref = fp8, test = nvfp4): mean KLD(ref || test) from the two top-K lists plus a leftover
bucket; an id missing from one list gets that list's smallest listed logprob (an upper bound) and is counted;
top-1 agreement; delta NLL (test - ref) on the target token; 64-row block bootstrap; by region."""
from __future__ import annotations
import hashlib
import json
import math
from .. import engine
from ..stats import ROW_BLOCK, block_bootstrap

NAME = "kld"
TAIL = 3072
COPY = 1536
UNSEEN = 1536
SCORE_TOP = 256
CONTEXTS = (32768, 65536, 131072, 262144)
OPTIONAL_CONTEXT = 500000
COPY_DEPTH = 0.10
BOS_TEXT = "<|begin_of_text|>"
EPS = 1e-12
LEFT_MIN = 1e-9
REGIONS = ("copy", "unseen")


# ------------------------------------------------------------------ stream
def bos_id(counter) -> int:
    """The BOS id from the exact tokenizer (special literal parsed). Needs an exact counter."""
    tok = getattr(counter, "_tok", None)
    if tok is None:
        raise engine.EngineError("an exact tokenizer is required for the KLD stream (approximate counter has no ids)")
    ids = tok.encode(BOS_TEXT, parse_special=True)
    if len(ids) != 1:
        raise engine.EngineError(f"{BOS_TEXT} did not encode to one id: {ids}")
    return ids[0]


def build_stream(ctx: int, seed: int, counter, bos: int | None = None, idx: int = 0) -> dict:
    """{ctx, ids, first, copy_src, copy_start, ids_sha256}. Deterministic in (ctx, seed, idx, tokenizer)."""
    from .. import rng as rngmod
    from .common import corpus
    if ctx < TAIL + 2048:
        raise ValueError("ctx too small for the 3,072-token tail")
    bos = bos_id(counter) if bos is None else bos
    r = rngmod.rng(seed, NAME, ctx, idx)
    code_len = ctx - TAIL - 1  # after BOS
    need = code_len + UNSEEN
    text, _ = corpus().filler(counter, int(need * 1.02) + 64, r)
    ids = counter.encode(text)
    if len(ids) < need:
        raise engine.EngineError(f"not enough code tokens: {len(ids)} < {need}")
    code, unseen = ids[:code_len], ids[code_len:code_len + UNSEEN]
    src = int(COPY_DEPTH * code_len)
    copy = code[src:src + COPY]
    stream = [bos] + code + copy + unseen
    assert len(stream) == ctx and len(copy) == COPY and len(unseen) == UNSEEN
    first = len(stream) - TAIL - 1
    return {"ctx": ctx, "ids": stream, "first": first, "copy_src": 1 + src, "copy_start": len(stream) - TAIL,
            "ids_sha256": hashlib.sha256(json.dumps(stream).encode()).hexdigest()}


# ------------------------------------------------------------------ engine driver
def run_stream(scorer, stream: dict, top: int = SCORE_TOP) -> tuple[str, list]:
    """Score one stream on a started EngineScorer. Returns (status, rows). score_top is forced to 1..256."""
    if not 1 <= top <= SCORE_TOP:
        raise ValueError("score_top must be 1..256; score_top 0 is never used")
    status, text = scorer.score(stream["ids"], stream["first"], top=top)
    if status != "ok":
        return status, []
    rows = engine.parse_rows(text)
    align(rows, stream["ids"], stream["first"])
    return "ok", rows


def align(rows: list, ids: list[int], first: int) -> int:
    """Check the pos/target alignment on the first row, then that every row has the expected pos and target.
    Returns the shift (1: pos is the source position, target == ids[pos+1])."""
    shift = engine.pos_shift(rows, ids)
    want = len(ids) - 1 - first
    if len(rows) != want:
        raise ValueError(f"expected {want} score rows, got {len(rows)}")
    for k, r in enumerate(rows):
        if r.pos != first + k + (1 - shift):
            raise ValueError(f"row {k}: pos {r.pos}, expected {first + k + (1 - shift)}")
        if r.target != ids[r.pos + shift]:
            raise ValueError(f"row {k}: target {r.target} differs from the stream")
    return shift


# ------------------------------------------------------------------ metrics
def top1(row) -> int:
    return min(row.top.items(), key=lambda kv: (-kv[1], kv[0]))[0]


def row_kld(a, b) -> tuple[float, int]:
    """KLD(a || b) for two rows (a = reference). Over the union of listed ids; an id missing from a list gets that
    list's smallest listed logprob (upper bound, counted in the second return value). The leftover mass of each
    list (1 - sum over the union, floored at 0) is one more bucket; a leftover below 1e-9 in `a` is dropped, a
    zero leftover in `b` is floored at 1e-12."""
    ids = set(a.top) | set(b.top)
    min_a, min_b = min(a.top.values()), min(b.top.values())
    missing = 0
    pa, pb = {}, {}
    for i in ids:
        if i in a.top:
            pa[i] = math.exp(a.top[i])
        else:
            pa[i] = math.exp(min_a)
            missing += 1
        if i in b.top:
            pb[i] = math.exp(b.top[i])
        else:
            pb[i] = math.exp(min_b)
            missing += 1
    kld = sum(p * math.log(p / pb[i]) for i, p in pa.items())
    la = max(0.0, 1.0 - sum(pa.values()))
    lb = max(0.0, 1.0 - sum(pb.values()))
    if la > LEFT_MIN:
        kld += la * math.log(la / max(lb, EPS))
    return kld, missing


def compare_rows(ref: list, test: list) -> dict:
    """Per-row arrays for two aligned row lists (same pos and target in the same order)."""
    if len(ref) != len(test):
        raise ValueError(f"row count differs: {len(ref)} vs {len(test)}")
    klds, agree, dnll, missing = [], [], [], 0
    for a, b in zip(ref, test):
        if (a.pos, a.target) != (b.pos, b.target):
            raise ValueError(f"rows not aligned at pos {a.pos}/{b.pos}")
        k, m = row_kld(a, b)
        klds.append(k)
        missing += m
        agree.append(1.0 if top1(a) == top1(b) else 0.0)
        dnll.append(-b.lp_target - (-a.lp_target))
    return {"kld": klds, "top1": agree, "dnll": dnll, "missing_ids": missing}


def _agg(v: list) -> dict:
    return block_bootstrap(v, ROW_BLOCK)


def metrics(ref: list, test: list, copy_rows: int = COPY) -> dict:
    """Mean KLD, top-1 agreement and delta NLL (test - ref) with block-bootstrap intervals, overall and by region
    (copy tail = first `copy_rows` rows, unseen tail = the rest). Also the count of ids that were missing from a
    top-K list."""
    c = compare_rows(ref, test)
    out = {"n_rows": len(ref), "missing_ids": c["missing_ids"]}
    for name, key in (("kld", "kld"), ("top1", "top1"), ("dnll", "dnll")):
        out[name] = _agg(c[key])
    out["mean_kld"] = out["kld"]["mean"]
    out["top1_agreement"] = out["top1"]["mean"]
    out["regions"] = {}
    for region, sl in (("copy", slice(0, copy_rows)), ("unseen", slice(copy_rows, None))):
        out["regions"][region] = {k: _agg(c[k][sl]) for k in ("kld", "top1", "dnll")}
        out["regions"][region]["n_rows"] = len(c["kld"][sl])
    return out


def load_entry_rows(entry: dict) -> tuple[list, list]:
    """(rows, ids) from a results entry {rows_path, ids_path, first}."""
    with open(entry["ids_path"]) as f:
        ids = json.load(f)
    with open(entry["rows_path"]) as f:
        rows = engine.parse_rows(f.read())
    align(rows, ids, entry["first"])
    return rows, ids


def kld_fn(ctx: int, a_entry: dict, b_entry: dict) -> dict:
    """For report.compare(kld_fn=...): {"mean_kld", "top1", ...} of b (nvfp4) against a (fp8) at one context."""
    ra, ia = load_entry_rows(a_entry)
    rb, ib = load_entry_rows(b_entry)
    if ia != ib:
        raise ValueError(f"ctx {ctx}: the two runs scored different token streams")
    m = metrics(ra, rb)
    return {"mean_kld": m["mean_kld"], "top1": m["top1_agreement"], "dnll": m["dnll"]["mean"],
            "missing_ids": m["missing_ids"], "regions": {k: {"mean_kld": v["kld"]["mean"], "top1": v["top1"]["mean"]}
                                                          for k, v in m["regions"].items()}}


ESTIMATOR_CHOICES = ("legacy", "exact", "coarse")
def kld_fn_for(estimator: str = "legacy", log: list | None = None):
    """A `report.compare(kld_fn=...)` callback with a selectable estimator (transition from the top-K estimator).
    Text entries ({rows_path, ids_path, first}) only support `legacy`. Binary entries ({rows_bin, offset, n_rows,
    n_vocab, ids_path, first}, written by the whole-row scorer, see iq.kldfull) support all three, and every
    call also reports all three means under "estimators". `legacy` on binary rows is the old estimator fed with
    the top 256 of the full rows. Each result is appended to `log` (ctx, estimators) for printing both."""
    if estimator not in ESTIMATOR_CHOICES:
        raise ValueError(f"estimator must be one of {ESTIMATOR_CHOICES}")
    def fn(ctx: int, a_entry: dict, b_entry: dict) -> dict:
        if "rows_bin" not in a_entry and "rows_bin" not in b_entry:
            if estimator != "legacy":
                raise ValueError(f"estimator {estimator} needs binary rows (the run used score_top 1..256 text rows)")
            r = kld_fn(ctx, a_entry, b_entry)
            r["estimators"] = {"legacy": r["mean_kld"]}
        else:
            from .. import kldfull
            with open(a_entry["ids_path"]) as f:
                ids = json.load(f)
            with open(b_entry["ids_path"]) as f:
                if ids != json.load(f):
                    raise ValueError(f"ctx {ctx}: the two runs scored different token streams")
            c = kldfull.compare_rows_files(a_entry["rows_bin"], b_entry["rows_bin"], a_entry["n_vocab"],
                                           a_entry.get("offset", 0), b_entry.get("offset", 0), a_entry["n_rows"],
                                           ids=ids, first=a_entry["first"])
            n = len(c["pos"])
            mean = {e: sum(c[e]) / n for e in ESTIMATOR_CHOICES}
            r = {"mean_kld": mean[estimator], "top1": sum(c["top1"]) / n, "dnll": sum(c["dnll"]) / n,
                 "missing_ids": 0, "estimators": mean,
                 "regions": {name: {"mean_kld": sum(c[estimator][sl]) / len(c[estimator][sl]),
                                    "top1": sum(c["top1"][sl]) / len(c["top1"][sl])}
                             for name, sl in (("copy", slice(0, COPY)), ("unseen", slice(COPY, None)))
                             if c[estimator][sl]}}
        if log is not None:
            log.append((ctx, r["estimators"]))
        return r
    return fn
def score_to_files(scorer, stream: dict, rows_out: str, ids_out: str) -> dict:
    """Run one stream and save its rows text and ids. Returns a results `kld` entry (status ok) or a refusal entry."""
    status, rows = run_stream(scorer, stream)
    with open(ids_out, "w") as f:
        json.dump(stream["ids"], f)
    if status != "ok":
        entry = {"status": status, "ids_path": ids_out, "first": stream["first"], "ids_sha256": stream["ids_sha256"],
                 "n_tokens": len(stream["ids"])}
        msg = getattr(scorer, "last_message", None)
        entry["message"] = msg or "(the engine's refusal text was not captured)"
        pool = scorer.kv_pool() if hasattr(scorer, "kv_pool") else None
        if pool:
            entry["kv_pool_positions"] = pool["positions"]
            if len(stream["ids"]) > pool["slot_reach"]:
                entry["cause"] = (f"the engine's KV pool holds {pool['positions']} positions (start log `KV pool` line, "
                                  f"sized from the VRAM left after the weights); the stream is {len(stream['ids'])} "
                                  "tokens, so the engine refuses it. Free VRAM on the card or score a shorter stream.")
        return entry
    with open(rows_out, "w") as f:
        for r in rows:
            f.write(f"{r.pos} {r.target} {r.lp_target!r} {r.lse!r} "
                    + " ".join(f"{i}:{lp!r}" for i, lp in r.top.items()) + "\n")
    return {"status": "ok", "rows_path": rows_out, "ids_path": ids_out, "first": stream["first"],
            "n_rows": len(rows), "ids_sha256": stream["ids_sha256"]}
