"""results.json / summary.md per run, and `compare` with the pre-registered gates G1-G4 (plan.md)."""
from __future__ import annotations

import hashlib
import json
import os
from collections import defaultdict

from . import stats
from .profiles import MANDATORY_ACC

# Pre-registered thresholds (docs/quality.md must quote these constants)
G1_MARGIN_PP = 5.0
G2_MARGIN_PP = 10.0
G3_RECALL_MARGIN_PP = 10.0
G3_FP_MARGIN_PP = 10.0
G4_MAX_KLD = 0.0100
G4_MIN_TOP1 = 0.95
G4_DEPTH_GROWTH = 2.0
G4_CTX_RANGE = (32 * 1024, 256 * 1024)
# Phase II gates T, S, U, A (proposed, the user confirms; docs/quality.md "Pre-registered gates, Phase II additions").
# They use the three-valued rule of tri_state(): pass, FAIL or INCONCLUSIVE. G1-G4 above are unchanged.
TRUNC_MARGIN_PP = 2.0
TRUNC_GATE_ENFORCED = True
SEM_MARGIN_PP = 5.0
UNINT_MARGIN_PP = 5.0
ADH_MARGIN_PP = 5.0
VALID_MIN_ITEMS = 300
VALID_MIN_FP8_SCORE = 0.70
SMOKE_TEXT = "SMOKE: no verdict"


class CompareError(Exception):
    pass


# ---------------------------------------------------------------- results files
def new_results(run: dict) -> dict:
    return {"schema": 1, "run": run, "items": [], "capacity_refused": [], "kld": {}, "complete": False}


ANSWER_MAX_CHARS = 4000
def truncated(item: dict) -> bool:
    """A reply that ended with finish=length hit the harness max_tokens cap: a harness-limit event."""
    return item.get("finish_reason") == "length"
def add_item(res: dict, *, test: str, ctx: int, item_id: str, cluster: str, prompt_hash: str, score: float,
             metrics: dict | None = None, answer: str | None = None, finish_reason: str | None = None,
             completion_tokens: int | None = None, semantic_key: str | None = None, prompt_tokens: int | None = None,
             seconds: float | None = None, timings: dict | None = None, reasoning_tail: str | None = None) -> None:
    it = {"test": test, "ctx": ctx, "item_id": item_id, "cluster": cluster, "prompt_hash": prompt_hash,
          "score": float(score)}
    if answer is not None:
        it["answer"] = answer[:ANSWER_MAX_CHARS]
        it["answer_truncated"] = len(answer) > ANSWER_MAX_CHARS
    it["finish_reason"] = finish_reason
    it["completion_tokens"] = completion_tokens
    if metrics:
        it["metrics"] = metrics
    for k, v in (("semantic_key", semantic_key), ("prompt_tokens", prompt_tokens), ("seconds", seconds),
                 ("timings", timings), ("reasoning_tail", reasoning_tail)):
        if v is not None:  # optional fields keep results.json of older runs and default runs unchanged
            it[k] = v
    res["items"].append(it)


def add_refused(res: dict, *, test: str, ctx: int, item_id: str, prompt_hash: str, note: str = "") -> None:
    res["capacity_refused"].append({"test": test, "ctx": ctx, "item_id": item_id, "prompt_hash": prompt_hash,
                                    "note": note})


def done_hashes(res: dict) -> set:
    return {i["prompt_hash"] for i in res["items"]} | {i["prompt_hash"] for i in res["capacity_refused"]}


def write_results(res: dict, out_dir: str) -> str:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "results.json")
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(res, f, indent=1)
    os.replace(tmp, path)
    return path


def load_results(path: str) -> dict:
    if os.path.isdir(path):
        path = os.path.join(path, "results.json")
    with open(path) as f:
        return json.load(f)


def per_test_means(res: dict) -> dict:
    """Per test: n, mean over all items, count of finish=length items, and n/mean excluding them (None if none left)."""
    acc = defaultdict(list)
    for i in res["items"]:
        acc[i["test"]].append(i)
    out = {}
    for t, v in sorted(acc.items()):
        keep = [i["score"] for i in v if not truncated(i)]
        out[t] = {"n": len(v), "mean": sum(i["score"] for i in v) / len(v), "truncated": len(v) - len(keep),
                  "n_excl": len(keep), "mean_excl": sum(keep) / len(keep) if keep else None}
    return out
def truncation_counts(res: dict) -> dict:
    """{"total": n finish=length items, "by_test": {test: n}}. Items with several scores per reply (needle) each count."""
    by = defaultdict(int)
    for i in res["items"]:
        if truncated(i):
            by[i["test"]] += 1
    return {"total": sum(by.values()), "by_test": dict(sorted(by.items()))}
def _pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def summary_md(res: dict) -> str:
    run = res["run"]
    lines = [f"# inkling2-quality run: kv={run.get('kv')} profile={run.get('profile')}", "",
             f"- seed {run.get('seed')}, max-context {run.get('max_context')}, build {run.get('build_store_path')}",
             f"- engine args: {' '.join(run.get('engine_args') or []) or '(none)'}",
             f"- context(s): {run.get('context')}, effort {run.get('effort')}",
             f"- argv: {' '.join(run.get('argv') or [])}",
             f"- prompt hashes: {sum(len(v) for v in (run.get('prompt_hashes') or {}).values())}, digest "
             + hashlib.sha256(json.dumps(run.get('prompt_hashes') or {}, sort_keys=True).encode()).hexdigest()[:16],
             f"- token counts approximate: {run.get('tokens', {}).get('approx')}",
             f"- complete: {res.get('complete')}", "", "| test | items | mean score | finish=length | mean excl. truncated (n) |", "|---|---|---|---|---|"]
    for t, s in per_test_means(res).items():
        lines.append(f"| {t} | {s['n']} | {100 * s['mean']:.1f}% | {s['truncated']} | "
                     f"{_pct(s['mean_excl'])} ({s['n_excl']}) |")
    tc = truncation_counts(res)
    lines += ["", f"finish=length replies (hit max_tokens, a harness limit, not retrieval evidence): {tc['total']} items"
              + (f" {tc['by_test']}" if tc["total"] else "")]
    rates = [f"{t} {s['truncated']}/{s['n']} ({100 * s['truncated'] / s['n']:.1f}%)" for t, s in per_test_means(res).items()]
    if rates:
        lines += ["", "finish=length rate per test (items): " + ", ".join(rates)]
    if res["capacity_refused"]:
        lines += ["", f"capacity_refused: {len(res['capacity_refused'])} items (not counted as failures)"]
    if res.get("kld"):
        lines += ["", "| ctx | kld entry |", "|---|---|"]
        for c, v in sorted(res["kld"].items(), key=lambda kv: int(kv[0])):
            lines.append(f"| {c} | {json.dumps({k: v[k] for k in v if k != 'rows_path'})} |")
    if run.get("profile") == "smoke":
        lines += ["", SMOKE_TEXT]
    lines += ["", "Nothing here is a verdict; use `inkling2-quality compare` on an fp8 and an nvfp4 run.", ""]
    return "\n".join(lines)


def write_summary(res: dict, out_dir: str) -> str:
    path = os.path.join(out_dir, "summary.md")
    with open(path, "w") as f:
        f.write(summary_md(res))
    return path


# ---------------------------------------------------------------- compare
def _index(res: dict) -> dict:
    return {(i["test"], i["item_id"]): i for i in res["items"]}


def _refused_keys(res: dict) -> set:
    return {(r["test"], r["item_id"]) for r in res["capacity_refused"]}


def paired_items(a: dict, b: dict, cross_model: bool = False, allow_missing_key: bool = False) -> tuple[list, list]:
    """Pair items of a and b by (test, item_id); refuse on seed/max-context mismatch or differing prompt hashes.
    Items refused by either build are excluded and listed. cross_model: two models tokenize differently, so
    max_context and prompt_hash may differ; seed and profile must match and every pair must carry equal
    semantic_key values (a missing key is refused unless allow_missing_key)."""
    ra, rb = a["run"], b["run"]
    for k in (("seed", "profile") if cross_model else ("seed", "max_context")):
        if ra.get(k) != rb.get(k):
            raise CompareError(f"{k} differs: {ra.get(k)!r} vs {rb.get(k)!r}")
    ia, ib = _index(a), _index(b)
    skip = _refused_keys(a) | _refused_keys(b)
    pairs = []
    for key in sorted(set(ia) & set(ib)):
        if key in skip:
            continue
        if cross_model:
            ka, kb = ia[key].get("semantic_key"), ib[key].get("semantic_key")
            if ka is None or kb is None:
                if not allow_missing_key:
                    raise CompareError(f"semantic_key missing for {key}; pairing is unchecked "
                                       "(rerun with the current harness, or pass --allow-missing-key)")
            elif ka != kb:
                raise CompareError(f"semantic_key differs for {key}: not the same task")
        elif ia[key]["prompt_hash"] != ib[key]["prompt_hash"]:
            raise CompareError(f"prompt hash differs for {key}")
        pairs.append((ia[key], ib[key]))
    only = (set(ia) ^ set(ib)) - skip
    if only:
        raise CompareError(f"{len(only)} items present in only one run, e.g. {sorted(only)[0]}")
    return pairs, sorted(skip)


def _boot(pairs, metric=None) -> dict:
    trip = []
    for x, y in pairs:
        if metric:
            if metric not in (x.get("metrics") or {}) or metric not in (y.get("metrics") or {}):
                continue
            trip.append((x["cluster"], x["metrics"][metric], y["metrics"][metric]))
        else:
            trip.append((x["cluster"], x["score"], y["score"]))
    r = stats.paired_cluster_bootstrap(trip)
    r["discordance"] = stats.discordance(trip)
    r["binomial"] = stats.exact_binomial(r["discordance"]["worse"], r["discordance"]["better"])
    return r


def _mean(ps, k) -> float | None:
    return sum(p[k]["score"] for p in ps) / len(ps) if ps else None
def _truncation(a: dict, b: dict, by_test: dict) -> dict:
    """Per test, the paired score of a and b over all pairs and over pairs where neither reply hit finish=length,
    plus each format's count of finish=length items. Informational; the gates still use all items."""
    out = {"a": truncation_counts(a), "b": truncation_counts(b), "tests": {}}
    for t, ps in sorted(by_test.items()):
        keep = [(x, y) for x, y in ps if not truncated(x) and not truncated(y)]
        def pair(q):
            return {"n": len(q), "a": (sum(x["score"] for x, _ in q) / len(q)) if q else None,
                    "b": (sum(y["score"] for _, y in q) / len(q)) if q else None}
        out["tests"][t] = {"all": pair(ps), "excl_truncated": pair(keep),
                           "truncated_a": sum(truncated(x) for x, _ in ps), "truncated_b": sum(truncated(y) for _, y in ps)}
    return out
def _gate(ok: bool | None) -> str:
    return "n/a" if ok is None else ("pass" if ok else "FAIL")


def tri_state(lower: float, upper: float, margin: float, kind: str) -> str:
    """Three-valued gate on a one-sided 95% bound pair. kind 'loss' (harm = the score drops): pass if lower >= -margin,
    FAIL if upper < -margin (the whole interval is beyond the margin), else INCONCLUSIVE. kind 'increase' (harm = the
    rate rises): pass if upper <= +margin, FAIL if lower > +margin, else INCONCLUSIVE."""
    if kind == "loss":
        return "pass" if lower >= -margin else ("FAIL" if upper < -margin else "INCONCLUSIVE")
    if kind == "increase":
        return "pass" if upper <= margin else ("FAIL" if lower > margin else "INCONCLUSIVE")
    raise ValueError(f"unknown tri_state kind {kind!r}")
def _boot_trip(trip: list) -> dict:
    r = stats.paired_cluster_bootstrap(trip)
    r["discordance"] = stats.discordance(trip)
    r["binomial"] = stats.exact_binomial(r["discordance"]["worse"], r["discordance"]["better"])
    return r
def _semantic_ok(it: dict) -> float:
    return 1.0 if it["score"] == 1.0 and not (it.get("metrics") or {}).get("decoy_arg") else 0.0
def _gate_s(by_test: dict) -> dict:
    trip = [(x["cluster"], _semantic_ok(x), _semantic_ok(y)) for x, y in by_test.get("toolcall", [])]
    if not trip:
        return {"gate": "n/a"}
    r = _boot_trip(trip)
    r["gate"] = tri_state(r["lower"], r["upper"], SEM_MARGIN_PP, "loss")
    return r
def _gate_u(by_test: dict) -> dict:
    ps = by_test.get("codeedit", [])
    trip = [(x["cluster"], x["metrics"]["unintended"], y["metrics"]["unintended"]) for x, y in ps
            if "unintended" in (x.get("metrics") or {}) and "unintended" in (y.get("metrics") or {})]
    if not trip:
        return {"gate": "n/a"}
    r = _boot_trip(trip)
    r["gate"] = tri_state(r["lower"], r["upper"], UNINT_MARGIN_PP, "increase")
    return r
def _gate_a(by_test: dict) -> dict:
    """One reply per (test, cluster); replies that hit finish=length or the stored-answer cap in either run are skipped."""
    from .adherence import adherent
    trip = []
    for t, ps in sorted(by_test.items()):
        groups = defaultdict(list)
        for x, y in ps:
            groups[x["cluster"]].append((x, y))
        for cl, g in sorted(groups.items()):
            x, y = g[0]
            if any(truncated(i) or i.get("answer_truncated") for i in (x, y)):
                continue
            va, vb = adherent(t, x, len(g)), adherent(t, y, len(g))
            if va is None or vb is None:
                continue
            trip.append((f"{t}|{cl}", float(va), float(vb)))
    if not trip:
        return {"gate": "n/a"}
    r = _boot_trip(trip)
    r["gate"] = tri_state(r["lower"], r["upper"], ADH_MARGIN_PP, "loss")
    return r
CROSS_MODEL_BANNER = ("model comparison: decision aid, margins inherited from the KV gates "
                      "(OPEN: user confirms); no KLD or top-1 across models, G4 not evaluated")
def _label(run: dict, default) -> str:
    return run.get("label") or run.get("kv") or default
def _prompt_token_ratio(pairs: list) -> dict:
    """Per context, median of b/a prompt_tokens over prompts (one value per cluster) present in both runs."""
    seen, by_ctx = set(), defaultdict(list)
    for x, y in pairs:
        pa, pb = x.get("prompt_tokens"), y.get("prompt_tokens")
        if pa and pb and x["cluster"] not in seen:
            seen.add(x["cluster"])
            by_ctx[x["ctx"]].append(pb / pa)
    return {c: {"n": len(v), "median_b_over_a": sorted(v)[len(v) // 2] if len(v) % 2 else
                (sorted(v)[len(v) // 2 - 1] + sorted(v)[len(v) // 2]) / 2} for c, v in sorted(by_ctx.items())}
def compare(a: dict, b: dict, floor: dict | None = None, kld_fn=None, cross_model: bool = False,
            allow_missing_key: bool = False, floor_cited: str | None = None) -> dict:
    """a = fp8 reference run, b = nvfp4 run, floor = optional fp8 rerun (noise floor). `kld_fn(ctx, a_entry,
    b_entry)` returns {"mean_kld","top1"} for a context; without it G4 reads b['kld'][ctx]['vs_ref'] if present.
    cross_model: a and b are different models (labels from run.label); pairs by semantic_key, G4 is skipped and any
    kld entry is refused."""
    smoke = a["run"].get("profile") == "smoke" or b["run"].get("profile") == "smoke"
    if cross_model and (a.get("kld") or b.get("kld")):
        raise CompareError("kld entries present: KLD and top-1 are never compared across models")
    pairs, refused = paired_items(a, b, cross_model, allow_missing_key)
    by_test = defaultdict(list)
    for x, y in pairs:
        by_test[x["test"]].append((x, y))
    out: dict = {"profile": "smoke" if smoke else "full", "capacity_refused": [list(k) for k in refused],
                 "a_kv": _label(a["run"], "a") if cross_model else a["run"].get("kv"),
                 "b_kv": _label(b["run"], "b") if cross_model else b["run"].get("kv"), "tests": {}, "gates": {}}
    if cross_model:
        out["cross_model"] = CROSS_MODEL_BANNER
        out["prompt_tokens_ratio"] = _prompt_token_ratio(pairs)

    pool = [p for t in MANDATORY_ACC for p in by_test.get(t, [])]
    g1 = _boot(pool)
    g1["gate"] = _gate(g1["lower"] >= -G1_MARGIN_PP) if pool else "n/a"
    out["gates"]["G1"] = g1

    g2 = {}
    for t in MANDATORY_ACC:
        if t in by_test:
            r = _boot(by_test[t])
            r["gate"] = _gate(r["lower"] >= -G2_MARGIN_PP)
            r["fp8_mean"] = sum(x["score"] for x, _ in by_test[t]) / len(by_test[t])
            g2[t] = r
    out["gates"]["G2"] = g2
    out["truncation"] = _truncation(a, b, by_test)
    # Operational split: G1/G2 recomputed on pairs where neither reply hit finish=length. Reported only.
    def _keep(ps):
        return [(x, y) for x, y in ps if not truncated(x) and not truncated(y)]
    pool_x = _keep(pool)
    gx1 = _boot(pool_x)
    gx1["gate"] = _gate(gx1["lower"] >= -G1_MARGIN_PP) if pool_x else "n/a"
    gx2 = {}
    for t in g2:
        kp = _keep(by_test[t])
        if kp:
            r = _boot(kp)
            r["gate"] = _gate(r["lower"] >= -G2_MARGIN_PP)
            gx2[t] = r
    out["gates_excl_trunc"] = {"G1": gx1, "G2": gx2, "note": "reported, not in verdict"}
    # Gate T: prompt-level paired bootstrap of the finish=length rate difference (b - a).
    recs = defaultdict(lambda: [0.0, 0.0])
    for x, y in pairs:
        rec = recs[x["cluster"]]
        rec[0] = max(rec[0], float(truncated(x)))
        rec[1] = max(rec[1], float(truncated(y)))
    gt = stats.paired_cluster_bootstrap([(k, v[0], v[1]) for k, v in sorted(recs.items())])
    gt["rate_a_pp"] = 100.0 * sum(v[0] for v in recs.values()) / len(recs) if recs else None
    gt["rate_b_pp"] = 100.0 * sum(v[1] for v in recs.values()) / len(recs) if recs else None
    gt["gate"] = tri_state(gt["lower"], gt["upper"], TRUNC_MARGIN_PP, "increase") if recs else "n/a"
    gt["proposal"] = not TRUNC_GATE_ENFORCED
    gt["enforced"] = TRUNC_GATE_ENFORCED
    out["gates"]["T"] = gt
    out["gates"]["S"] = _gate_s(by_test)
    out["gates"]["U"] = _gate_u(by_test)
    out["gates"]["A"] = _gate_a(by_test)
    for t, ps in by_test.items():
        if t not in g2:
            r = _boot(ps)
            r["note"] = "reported, not gated"
            out["tests"][t] = r

    g3 = {"gate": "n/a"}
    if "contradiction" in by_test:
        rec = _boot(by_test["contradiction"], "recall")
        fp = _boot(by_test["contradiction"], "fp")
        ok = None
        if rec["n_items"] and fp["n_items"]:
            ok = rec["lower"] >= -G3_RECALL_MARGIN_PP and fp["upper"] <= G3_FP_MARGIN_PP
        g3 = {"recall": rec, "fp": fp, "gate": _gate(ok)}
    out["gates"]["G3"] = g3

    g4 = {"gate": "n/a", "contexts": {}}
    ctxs = sorted(int(c) for c in (b.get("kld") or {}) if not cross_model and G4_CTX_RANGE[0] <= int(c) <= G4_CTX_RANGE[1])
    if ctxs:
        ok = True
        for c in ctxs:
            be = b["kld"][str(c)]
            ae = (a.get("kld") or {}).get(str(c), {})
            if be.get("status", "ok") != "ok" or ae.get("status", "ok") != "ok":
                g4["contexts"][c] = {"capacity_refused": True,
                                     **{k: e[k] for e in (ae, be) for k in ("message", "kv_pool_positions", "cause")
                                        if k in e}}
                continue
            r = kld_fn(c, ae, be) if kld_fn else be.get("vs_ref")
            if not r:
                g4["contexts"][c] = {"missing": True}
                ok = None if ok is True else ok
                continue
            g4["contexts"][c] = dict(r)
            if r["mean_kld"] > G4_MAX_KLD or r["top1"] < G4_MIN_TOP1:
                ok = False
        lo, hi = ctxs[0], ctxs[-1]
        cl, ch = g4["contexts"].get(lo, {}), g4["contexts"].get(hi, {})
        if lo != hi and "mean_kld" in cl and "mean_kld" in ch:
            g4["growth"] = ch["mean_kld"] / cl["mean_kld"] if cl["mean_kld"] > 0 else float("inf")
            if ch["mean_kld"] > G4_DEPTH_GROWTH * cl["mean_kld"]:
                ok = False
        g4["gate"] = _gate(ok)
        if floor is not None and kld_fn:
            g4["noise_floor"] = {}
            for c in ctxs:
                fe = (floor.get("kld") or {}).get(str(c))
                ae = (a.get("kld") or {}).get(str(c), {})
                if fe and fe.get("status") == "ok" and ae.get("status") == "ok":
                    g4["noise_floor"][c] = kld_fn(c, ae, fe)
    out["gates"]["G4"] = g4

    # validity (full profile only)
    n_pool = len(pool)
    val = {"items_in_G1": n_pool, "min_items": VALID_MIN_ITEMS, "fp8_scores": {t: r["fp8_mean"] for t, r in g2.items()},
           "noise_floor_reported": floor is not None, "noise_floor_cited": floor_cited}
    low = [t for t, m in val["fp8_scores"].items() if m < VALID_MIN_FP8_SCORE]
    val["fp8_below_70pct"] = low
    val["ok"] = n_pool >= VALID_MIN_ITEMS and not low and (floor is not None or bool(floor_cited))
    if floor is not None:
        fpairs, _ = paired_items(a, floor)
        out["noise_floor"] = _boot([p for t in MANDATORY_ACC for p in [q for q in fpairs if q[0]["test"] == t]])
    out["validity"] = val

    new = [out["gates"][k]["gate"] for k in ("S", "U", "A")] + ([gt["gate"]] if TRUNC_GATE_ENFORCED else [])
    gates = [g1["gate"]] + [g["gate"] for g in g2.values()] + [g3["gate"], g4["gate"]] + new
    if smoke:
        out["verdict"] = SMOKE_TEXT
    elif "FAIL" in gates:
        out["verdict"] = "FAIL"
    elif "INCONCLUSIVE" in new or not val["ok"]:
        out["verdict"] = "INCONCLUSIVE"
    else:
        out["verdict"] = "PASS"
    return out


def compare_md(c: dict) -> str:
    L = [f"# compare {c['a_kv']} (reference) vs {c['b_kv']}: {c['verdict']}", ""]
    if c.get("cross_model"):
        L += [c["cross_model"], ""]
        for ctx, r in c.get("prompt_tokens_ratio", {}).items():
            L.append(f"prompt_tokens ratio {c['b_kv']}/{c['a_kv']} at {int(ctx) // 1024}K: median "
                     f"{r['median_b_over_a']:.3f} over {r['n']} prompts")
        L.append("")
    g1 = c["gates"]["G1"]
    L.append(f"G1 composite: n={g1['n_items']} delta {g1['delta_pp']:+.2f} pp, lower bound {g1['lower']:+.2f} "
             f"(need >= -{G1_MARGIN_PP}) {g1['gate']}")
    for t, r in c["gates"]["G2"].items():
        L.append(f"G2 {t}: n={r['n_items']} delta {r['delta_pp']:+.2f} pp, lower {r['lower']:+.2f} "
                 f"(need >= -{G2_MARGIN_PP}), discordant {r['discordance']['worse']}/{r['discordance']['better']} "
                 f"(worse/better), exact p_loss {r['binomial']['p_loss']:.3f} {r['gate']}")
    gx = c.get("gates_excl_trunc")
    if gx:
        g = gx["G1"]
        L.append(f"operational split (pairs where neither reply is finish=length; reported, not in verdict): "
                 f"G1 n={g['n_items']} delta {g['delta_pp']:+.2f} pp, lower {g['lower']:+.2f} {g['gate']}")
        for t, r in gx["G2"].items():
            L.append(f"  G2 {t}: n={r['n_items']} delta {r['delta_pp']:+.2f} pp, lower {r['lower']:+.2f} "
                     f"discordant {r['discordance']['worse']}/{r['discordance']['better']} (worse/better) {r['gate']}")
    gt = c["gates"].get("T")
    if gt:
        if gt["gate"] == "n/a":
            L.append("T finish=length rate: n/a")
        else:
            L.append(f"T finish=length rate ({'in verdict' if gt.get('enforced') else 'PROPOSAL, not in verdict'}): "
                     f"prompts n={gt['n_clusters']}, {gt['rate_a_pp']:.1f}% vs {gt['rate_b_pp']:.1f}%, "
                     f"delta {gt['delta_pp']:+.2f} pp, lower {gt['lower']:+.2f}, upper {gt['upper']:+.2f} "
                     f"(pass if upper <= +{TRUNC_MARGIN_PP}, FAIL if lower > +{TRUNC_MARGIN_PP}) {gt['gate']}")
    for k, desc, m, rule in (("S", "semantic tool-call validity", SEM_MARGIN_PP, "loss"),
                             ("U", "unintended modification rate", UNINT_MARGIN_PP, "increase"),
                             ("A", "instruction adherence", ADH_MARGIN_PP, "loss")):
        g = c["gates"].get(k)
        if not g:
            continue
        if g["gate"] == "n/a":
            L.append(f"{k} {desc}: n/a")
            continue
        need = (f"pass if lower >= -{m}, FAIL if upper < -{m}" if rule == "loss"
                else f"pass if upper <= +{m}, FAIL if lower > +{m}")
        L.append(f"{k} {desc}: n={g['n_items']} clusters {g['n_clusters']}, delta {g['delta_pp']:+.2f} pp, "
                 f"lower {g['lower']:+.2f}, upper {g['upper']:+.2f} ({need}) {g['gate']}")
    L.append("tri-state: pass / FAIL / INCONCLUSIVE; a non-significant loss is INCONCLUSIVE, never pass; "
             "any FAIL fails the verdict, any INCONCLUSIVE among T, S, U, A makes it INCONCLUSIVE")
    g3 = c["gates"]["G3"]
    if "recall" in g3:
        L.append(f"G3 contradiction: recall lower {g3['recall']['lower']:+.2f} (>= -{G3_RECALL_MARGIN_PP}), "
                 f"FP upper {g3['fp']['upper']:+.2f} (<= +{G3_FP_MARGIN_PP}) {g3['gate']}")
    else:
        L.append("G3 contradiction: n/a")
    for t, r in c["tests"].items():
        L.append(f"{t} (reported, not gated): n={r['n_items']} delta {r['delta_pp']:+.2f} pp, lower {r['lower']:+.2f}")
    tr = c.get("truncation")
    if tr:
        L.append(f"finish=length replies (max_tokens hit; a harness limit, not retrieval evidence): "
                 f"{c['a_kv']} {tr['a']['total']} {tr['a']['by_test']}, {c['b_kv']} {tr['b']['total']} {tr['b']['by_test']}")
        for t, r in tr["tests"].items():
            al, ex = r["all"], r["excl_truncated"]
            L.append(f"  {t}: all n={al['n']} {_pct(al['a'])} vs {_pct(al['b'])}; excluding truncated n={ex['n']} "
                     f"{_pct(ex['a'])} vs {_pct(ex['b'])}; finish=length {r['truncated_a']} vs {r['truncated_b']}")
    g4 = c["gates"]["G4"]
    L.append(f"G4 teacher-forced (need mean KLD <= {G4_MAX_KLD}, top-1 >= {G4_MIN_TOP1}, KLD growth <= "
             f"{G4_DEPTH_GROWTH}x): {g4['gate']}")
    for k, v in g4["contexts"].items():
        L.append(f"  ctx {k // 1024}K: " + (f"KLD {v['mean_kld']:.5f} top-1 {v['top1']:.4f}" if "mean_kld" in v else str(v)))
    if "growth" in g4:
        L.append(f"  KLD growth {g4['growth']:.2f}x")
    for k, v in (g4.get("noise_floor") or {}).items():
        L.append(f"  fp8 rerun floor ctx {k // 1024}K: KLD {v['mean_kld']:.5f} top-1 {v['top1']:.4f}")
    v = c["validity"]
    L.append(f"validity: items {v['items_in_G1']}/{v['min_items']}, fp8 below 70%: {v['fp8_below_70pct'] or 'none'}, "
             f"noise floor reported: {v['noise_floor_reported']}"
             + (f", noise floor cited: {v['noise_floor_cited']}" if v.get("noise_floor_cited") else ""))
    if c["capacity_refused"]:
        L.append(f"capacity_refused (excluded): {len(c['capacity_refused'])}")
    L.append("")
    return "\n".join(L)

# ---------------------------------------------------------------- speed
def _median(v: list) -> float | None:
    v = sorted(v)
    if not v:
        return None
    return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
def speed_md(res: dict) -> str:
    """Per (test, ctx): median prompt and generation speed from the stored `timings` (llama.cpp-style keys
    prompt_per_second / predicted_per_second) and median request seconds. Items without timings are counted only."""
    groups = defaultdict(list)
    for i in res["items"]:
        groups[(i["test"], i["ctx"])].append(i)
    f = lambda x, d=1: "n/a" if x is None else f"{x:.{d}f}"
    L = ["# speed summary (from stored per-request timings; one value per request, needle replies counted per item)", "",
         "| test | ctx | items | with timings | median prompt tok/s | median decode tok/s | median seconds | median prompt tokens |",
         "|---|---|---|---|---|---|---|---|"]
    for (t, ctx), its in sorted(groups.items()):
        tm = [i["timings"] for i in its if i.get("timings")]
        L.append(f"| {t} | {ctx // 1024}K | {len(its)} | {len(tm)} | "
                 f"{f(_median([x['prompt_per_second'] for x in tm if x.get('prompt_per_second') is not None]))} | "
                 f"{f(_median([x['predicted_per_second'] for x in tm if x.get('predicted_per_second') is not None]))} | "
                 f"{f(_median([i['seconds'] for i in its if i.get('seconds') is not None]))} | "
                 f"{f(_median([i['prompt_tokens'] for i in its if i.get('prompt_tokens') is not None]), 0)} |")
    L.append("")
    return "\n".join(L)
