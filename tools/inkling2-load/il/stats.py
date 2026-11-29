"""Percentiles, Jain fairness index and the per-cell summary computed from raw request records."""
from __future__ import annotations
import math


def percentile(values, q):
    """Linear-interpolated percentile (q in 0..100) of a list; None for an empty list."""
    xs = sorted(v for v in values if v is not None)
    if not xs:
        return None
    if len(xs) == 1:
        return xs[0]
    k = (len(xs) - 1) * q / 100.0
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def pcts(values):
    xs = [v for v in values if v is not None]
    return {"n": len(xs), "mean": (sum(xs) / len(xs)) if xs else None,
            "p50": percentile(xs, 50), "p95": percentile(xs, 95), "p99": percentile(xs, 99),
            "max": max(xs) if xs else None}


def jain(xs):
    """Jain's fairness index (sum x)^2 / (n sum x^2): 1 = equal shares, 1/n = one party gets everything."""
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    s2 = sum(x * x for x in xs)
    if s2 == 0:
        return None
    return (sum(xs) ** 2) / (len(xs) * s2)


def summarize(records, wall_s, n_agents):
    """Summary of one cell from its request records (dicts as written to requests.jsonl)."""
    ok = [r for r in records if r.get("ok") and not r.get("cancelled")]
    errs = [r for r in records if not r.get("ok") and not r.get("cancelled")]
    canc = [r for r in records if r.get("cancelled")]
    itl = [g for r in ok for g in (r.get("itl_ms") or [])]
    comp_tokens = sum(r.get("completion_tokens") or 0 for r in ok)
    out = {
        "requests": {"total": len(records), "ok": len(ok), "errors": len(errs), "cancelled": len(canc),
                     "cancel_phase": _count(r.get("cancel_phase") for r in canc),
                     "error_kinds": _count(r.get("error") for r in errs),
                     "finish_reasons": _count(r.get("finish_reason") for r in ok)},
        "ttft_s": pcts([r.get("ttft_s") for r in ok]),
        "queue_s": pcts([r.get("queue_s") for r in ok]),
        "itl_ms": pcts(itl),
        "tpot_ms": pcts([r.get("tpot_ms") for r in ok]),
        "completion_s": pcts([r.get("completion_s") for r in ok]),
        "tokens": {"prompt": sum(r.get("prompt_tokens") or 0 for r in ok),
                   "cached": sum(r.get("cached_tokens") or 0 for r in ok),
                   "completion": comp_tokens},
        "wall_s": wall_s,
        "aggregate_completion_tok_s": (comp_tokens / wall_s) if wall_s > 0 else None,
    }
    agents = {}
    for r in records:
        agents.setdefault(r["agent"], []).append(r)
    per = {}
    for a, rs in sorted(agents.items()):
        aok = [r for r in rs if r.get("ok") and not r.get("cancelled")]
        toks = sum(r.get("completion_tokens") or 0 for r in aok)
        decode_s = sum(max(r["completion_s"] - r["ttft_s"], 0.0) for r in aok
                       if r.get("completion_s") is not None and r.get("ttft_s") is not None)
        dec_tok = sum(max((r.get("completion_tokens") or 0) - 1, 0) for r in aok if r.get("ttft_s") is not None)
        pre_rate = [r["prompt_tokens"] / r["ttft_s"] for r in aok
                    if r.get("prompt_tokens") and r.get("ttft_s")]
        per[a] = {"kind": rs[0].get("kind"), "requests": len(rs), "ok": len(aok),
                  "completion_tokens": toks,
                  "tok_s_over_wall": (toks / wall_s) if wall_s > 0 else None,
                  "decode_tok_s": (dec_tok / decode_s) if decode_s > 0 else None,
                  "prefill_tok_s_by_ttft": (sum(pre_rate) / len(pre_rate)) if pre_rate else None,
                  "ttft_s_p50": percentile([r.get("ttft_s") for r in aok], 50)}
    out["per_agent"] = per
    vals = list(per.values())
    out["fairness"] = {
        "n_agents": n_agents,
        "jain_tok_s_over_wall": jain([v["tok_s_over_wall"] or 0.0 for v in vals]),
        "jain_decode_tok_s": jain([v["decode_tok_s"] for v in vals if v["decode_tok_s"]]),
        "jain_prefill_tok_s": jain([v["prefill_tok_s_by_ttft"] for v in vals if v["prefill_tok_s_by_ttft"]]),
        "note": "jain_tok_s_over_wall mixes workload sizes in a heterogeneous mix; jain_decode_tok_s and "
                "jain_prefill_tok_s compare service rates and are the fairness figures to read there",
    }
    return out


def _count(items):
    d = {}
    for i in items:
        if i is None:
            continue
        d[str(i)] = d.get(str(i), 0) + 1
    return d
