"""Power simulation for the quality gates (a SIMULATION built from the observed results, not a measurement).

    python3 -m iq.power table
    python3 -m iq.power design --out DIR
    python3 -m iq.power dryrun --profile full2      (completed with the full2 profile)
    python3 -m iq.power toolcall-power              (SIMULATION of the toolcall gates, v2 against v3)

Model: the unit is the prompt (cluster). Observed per-prompt records (items, worse, better, truncated on either
side) of three comparisons against the same fp8 run are resampled with replacement. The true effect is forced to
0 by flipping the sign of each discordant event with p=0.5. The grid search uses an analytic cluster-robust
one-sided bound (ratio estimator over clusters); the chosen design is re-checked with
stats.paired_cluster_bootstrap.
"""
from __future__ import annotations
import argparse
import json
import math
import os
import random
import sys
from collections import defaultdict
from multiprocessing import Pool

from . import profiles, report, stats

TOOL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.normpath(os.path.join(TOOL_DIR, "..", "..", "results"))
REF = "2026-11-27-quality-full/fp8"
COMPARISONS = (("legacy", "2026-11-27-quality-full/nvfp4"), ("f6", "2026-11-28-quality-q3/nvfp4-f6"),
               ("k8v4", "2026-11-28-k8v4/full-k8v4"))
TESTS = profiles.MANDATORY_ACC
Z95 = stats.Z95
POWER_TARGET = 0.80
TARGET_SECONDS = 9000.0
CAP_TRIGGER_SHARE = 0.5
NEW_CAP = 12288
NEW_HEADROOM = 13312
OLD_CAP = 6144
SCALES = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0)
SENS_D = (0.02, 0.04)
DESIGN_D = 0.04  # design basis for near-zero-discordance tests: the upper sensitivity value (harder v2 variants)
SIM_SEED = 20261129


# ---------------------------------------------------------------- records from the result dirs
def load_records(root: str = RESULTS) -> dict:
    """{"recs": {cmp: [rec]}, "tokens": {fmt: {test: mean completion tokens per prompt}}, "pairs": {...}}.
    rec = (test, ctx, m, worse, better, trunc_a, trunc_b); a = fp8 reference, b = the compared format."""
    ref = report.load_results(os.path.join(root, REF))
    recs, tokens = {}, {}
    tokens["fp8"] = _mean_tokens(ref)
    for name, rel in COMPARISONS:
        other = report.load_results(os.path.join(root, rel))
        pairs, _ = report.paired_items(ref, other)
        by = defaultdict(list)
        for x, y in pairs:
            by[(x["test"], x["ctx"], x["cluster"])].append((x, y))
        out = []
        for (t, c, _cl), ps in sorted(by.items()):
            d = stats.discordance([(0, x["score"], y["score"]) for x, y in ps])
            out.append((t, c, len(ps), d["worse"], d["better"], any(report.truncated(x) for x, _ in ps),
                        any(report.truncated(y) for _, y in ps)))
        recs[name] = out
        tokens[name] = _mean_tokens(other)
    return {"recs": recs, "tokens": tokens}


def _mean_tokens(res: dict) -> dict:
    acc = defaultdict(dict)
    for i in res["items"]:
        if i.get("completion_tokens") is not None:
            acc[i["test"]].setdefault(i["cluster"], i["completion_tokens"])
    return {t: sum(v.values()) / len(v) for t, v in acc.items()}


def build_pool(data: dict) -> dict:
    """{(test, ctx): [rec]} pooled over the comparisons."""
    pool = defaultdict(list)
    for recs in data["recs"].values():
        for r in recs:
            pool[(r[0], r[1])].append(r[2:])
    return dict(pool)


def pool_for(pool: dict, test: str, ctx: int) -> list:
    if (test, ctx) in pool:
        return pool[(test, ctx)]
    ctxs = sorted(c for (t, c) in pool if t == test)
    lower = [c for c in ctxs if c <= ctx]
    return pool[(test, (lower or ctxs)[-1])]


# ---------------------------------------------------------------- table
def table_text(data: dict) -> str:
    lines = ["Observed discordance per test (a = fp8 reference, b = compared format; items = paired items)", "",
             "| comparison | test | items | worse | better | discordant | discordant with finish=length | trunc a | trunc b |",
             "|---|---|---|---|---|---|---|---|---|"]
    tot = defaultdict(lambda: [0, 0, 0, 0, 0, 0])

    def add(key, r):
        s = tot[key]
        s[0] += r[2]
        s[1] += r[3]
        s[2] += r[4]
        s[3] += (r[3] + r[4]) if (r[5] or r[6]) else 0
        s[4] += r[2] if r[5] else 0
        s[5] += r[2] if r[6] else 0

    for name, recs in data["recs"].items():
        per = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
        for r in recs:
            for dst in (per[r[0]], tot[("pooled", r[0])]):
                dst[0] += r[2]
                dst[1] += r[3]
                dst[2] += r[4]
                dst[3] += (r[3] + r[4]) if (r[5] or r[6]) else 0
                dst[4] += r[2] if r[5] else 0
                dst[5] += r[2] if r[6] else 0
        for t in sorted(per, key=lambda x: (x not in TESTS, x)):
            s = per[t]
            lines.append(f"| {name} | {t} | {s[0]} | {s[1]} | {s[2]} | {s[1] + s[2]} | {s[3]} | {s[4]} | {s[5]} |")
    for (_, t), s in sorted(tot.items(), key=lambda kv: (kv[0][1] not in TESTS, kv[0][1])):
        lines.append(f"| pooled | {t} | {s[0]} | {s[1]} | {s[2]} | {s[1] + s[2]} | {s[3]} | {s[4]} | {s[5]} |")
    lines += ["", "Per test and context (pooled over the three comparisons)", "",
              "| test | ctx | prompt records | items | worse | better |", "|---|---|---|---|---|---|"]
    byc = defaultdict(lambda: [0, 0, 0, 0])
    for recs in data["recs"].values():
        for r in recs:
            s = byc[(r[0], r[1])]
            s[0] += 1
            s[1] += r[2]
            s[2] += r[3]
            s[3] += r[4]
    for (t, c), s in sorted(byc.items(), key=lambda kv: (kv[0][0] not in TESTS, kv[0][0], kv[0][1])):
        lines.append(f"| {t} | {c} | {s[0]} | {s[1]} | {s[2]} | {s[3]} |")
    return "\n".join(lines)


def cap_evidence(data: dict) -> dict:
    """Share of discordant needle items that involve a truncated reply on either side, per comparison and pooled."""
    out, w_all, d_all = {}, 0, 0
    for name, recs in data["recs"].items():
        d = sum(r[3] + r[4] for r in recs if r[0] == "needle")
        w = sum(r[3] + r[4] for r in recs if r[0] == "needle" and (r[5] or r[6]))
        out[name] = {"discordant": d, "with_truncation": w}
        d_all += d
        w_all += w
    share = w_all / d_all if d_all else 0.0
    return {"per_comparison": out, "pooled_discordant": d_all, "pooled_with_truncation": w_all, "share": share,
            "triggered": share >= CAP_TRIGGER_SHARE}


# ---------------------------------------------------------------- simulation
def _stoch_round(x: float, rnd: random.Random) -> int:
    f = math.floor(x)
    return f + (1 if rnd.random() < x - f else 0)


def draw(rec: tuple, test: str, k: int, scenario: str, rnd: random.Random, synth_d: float | None) -> tuple:
    """One simulated cluster (m, worse, better, trunc_a, trunc_b) with true effect 0."""
    m, w, b, ta, tb = rec
    if test == "needle" and k != m:
        f = k / m
        w, b, m = _stoch_round(w * f, rnd), _stoch_round(b * f, rnd), k
        if w + b > m:
            b = m - w
    if scenario == "B" and (ta or tb):
        w = b = 0
        ta = tb = False
    if ta or tb:
        if rnd.random() < 0.5:
            w, b, ta, tb = b, w, tb, ta
    elif w + b:
        e = w + b
        w = sum(rnd.random() < 0.5 for _ in range(e))
        b = e - w
    if synth_d:
        for _ in range(m):
            if rnd.random() < synth_d:
                if rnd.random() < 0.5:
                    w += 1
                else:
                    b += 1
    return m, w, b, ta, tb


def bound(rows: list) -> tuple:
    """rows = [(m, d)], d = better - worse. Returns (delta_pp, lower_pp, upper_pp), cluster-robust ratio estimator."""
    k = len(rows)
    M = sum(r[0] for r in rows)
    if k < 2 or M == 0:
        return 0.0, -1e9, 1e9
    delta = sum(r[1] for r in rows) / M
    ss = sum((d - delta * m) ** 2 for m, d in rows)
    se = math.sqrt(k / (k - 1) * ss) / M
    return 100 * delta, 100 * (delta - Z95 * se), 100 * (delta + Z95 * se)


def simulate_once(design: dict, pool: dict, scenario: str, rnd: random.Random, synth: dict | None = None) -> dict:
    """{test: [(m, worse, better, ta, tb)]} for one simulated dataset of `design`."""
    synth = synth or {}
    out = {}
    for t, row in design["items"].items():
        cl = []
        for ctx, n in sorted(row.items()):
            src = pool_for(pool, t, ctx)
            for _ in range(n):
                cl.append(draw(src[rnd.randrange(len(src))], t, design["k"], scenario, rnd, synth.get(t)))
        out[t] = cl
    return out


def gate_flags(sim: dict) -> dict:
    """Analytic gate decisions for one simulated dataset."""
    pool_rows = [(c[0], c[2] - c[1]) for t in TESTS if t in sim for c in sim[t]]
    g1 = bound(pool_rows)[1] >= -report.G1_MARGIN_PP
    g2 = {t: bound([(c[0], c[2] - c[1]) for c in sim[t]])[1] >= -report.G2_MARGIN_PP for t in TESTS if t in sim}
    trows = [(1, float(c[4]) - float(c[3])) for t in sim for c in sim[t]]
    tg = bound(trows)[2] <= TRUNC_MARGIN_PP
    return {"G1": g1, "G2": g2, "T": tg, "joint": g1 and all(g2.values())}


TRUNC_MARGIN_PP = 2.0  # proposed truncation gate T (PROPOSAL; report.py adds the same constant in FEAT-003)


def _power_job(args) -> dict:
    design, pool, scenario, sims, seed, synth = args
    rnd = random.Random(seed)
    acc = {"G1": 0, "T": 0, "joint": 0, "G2": defaultdict(int)}
    for _ in range(sims):
        f = gate_flags(simulate_once(design, pool, scenario, rnd, synth))
        acc["G1"] += f["G1"]
        acc["T"] += f["T"]
        acc["joint"] += f["joint"]
        for t, v in f["G2"].items():
            acc["G2"][t] += v
    return {"G1": acc["G1"] / sims, "T": acc["T"] / sims, "joint": acc["joint"] / sims,
            "G2": {t: v / sims for t, v in acc["G2"].items()}}


def power_analytic(design, pool, scenario, sims=300, seed=SIM_SEED, synth=None) -> dict:
    return _power_job((design, pool, scenario, sims, seed, synth))


def _boot_job(args) -> dict:
    design, pool, scenario, seeds, reps, synth = args
    acc = {"G1": 0, "T": 0, "joint": 0, "G2": defaultdict(int)}
    for s in seeds:
        rnd = random.Random(s)
        sim = simulate_once(design, pool, scenario, rnd, synth)
        cid = [0]

        # one triple per item; the first item of a cluster carries the cluster's net difference
        def pooled(tests):
            tr = []
            for t in tests:
                for c in sim[t]:
                    cid[0] += 1
                    tr.append((cid[0], 0.0, float(c[2] - c[1])))
                    tr.extend((cid[0], 0.0, 0.0) for _ in range(c[0] - 1))
            return tr

        g1 = stats.paired_cluster_bootstrap(pooled([t for t in TESTS if t in sim]), reps=reps)["lower"] \
            >= -report.G1_MARGIN_PP
        g2 = {t: stats.paired_cluster_bootstrap(pooled([t]), reps=reps)["lower"] >= -report.G2_MARGIN_PP
              for t in TESTS if t in sim}
        tt = []
        for t in sim:
            for c in sim[t]:
                cid[0] += 1
                tt.append((cid[0], float(c[3]), float(c[4])))
        tg = stats.paired_cluster_bootstrap(tt, reps=reps)["upper"] <= TRUNC_MARGIN_PP
        acc["G1"] += g1
        acc["T"] += tg
        acc["joint"] += g1 and all(g2.values())
        for t, v in g2.items():
            acc["G2"][t] += v
    n = len(seeds)
    return {"G1": acc["G1"], "T": acc["T"], "joint": acc["joint"], "G2": dict(acc["G2"]), "n": n}


def power_bootstrap(design, pool, scenario, sims=400, reps=1000, workers=1, synth=None) -> dict:
    seeds = [SIM_SEED + 1000 + i for i in range(sims)]
    chunks = [seeds[i::max(1, workers * 4)] for i in range(max(1, workers * 4))]
    jobs = [(design, pool, scenario, c, reps, synth) for c in chunks if c]
    res = _map(_boot_job, jobs, workers)
    n = sum(r["n"] for r in res)
    g2 = defaultdict(int)
    for r in res:
        for t, v in r["G2"].items():
            g2[t] += v
    return {"G1": sum(r["G1"] for r in res) / n, "T": sum(r["T"] for r in res) / n,
            "joint": sum(r["joint"] for r in res) / n, "G2": {t: v / n for t, v in g2.items()}, "sims": n,
            "reps": reps}


def _map(fn, jobs, workers):
    if workers <= 1 or len(jobs) <= 1:
        return [fn(j) for j in jobs]
    with Pool(workers) as p:
        return p.map(fn, jobs)


# ---------------------------------------------------------------- designs and cost
def base_items() -> dict:
    full = profiles.ITEMS["full"]
    return {t: dict(full[t]) for t in TESTS}


def make_design(scales: dict, k: int) -> dict:
    base = base_items()
    items = {t: {c: max(1, round(n * scales.get(t, 1.0))) for c, n in row.items()} for t, row in base.items()}
    return {"k": k, "scales": dict(scales), "items": items}


def cost_seconds(design: dict, tokens: dict, trunc_rate: dict | None = None, cap_raised: bool = False) -> dict:
    """Estimated seconds per KV format from profiles.request_seconds' constants and each format's measured mean
    completion tokens per prompt (an estimate; deep-context speeds are unmeasured)."""
    out = {}
    for fmt, tok in tokens.items():
        total = 0.0
        per_test = {}
        for t, row in design["items"].items():
            s = sum(n * (c / profiles.PREFILL_TOK_S + tok.get(t, profiles.ANSWER_TOKENS) / profiles.DECODE_TOK_S
                         + profiles.OVERHEAD_S) for c, n in row.items())
            per_test[t] = s
        ret = sum(n * (c / profiles.PREFILL_TOK_S + tok.get("retention", 430) / profiles.DECODE_TOK_S
                       + profiles.OVERHEAD_S) for c, n in profiles.ITEMS["full"]["retention"].items())
        kld = sum(n * (c / profiles.PREFILL_TOK_S + 3072 / profiles.DECODE_TOK_S)
                  for c, n in profiles.ITEMS["full"]["kld"].items())
        extra = 0.0
        if cap_raised and trunc_rate:
            for t in ("needle", "crossfile"):
                nprompts = sum(design["items"][t].values())
                extra += nprompts * trunc_rate.get(t, 0.0) * (NEW_CAP - OLD_CAP) / profiles.DECODE_TOK_S
        total = sum(per_test.values()) + ret + kld + 2 * profiles.ENGINE_START_SECONDS + extra
        out[fmt] = {"seconds": total, "per_test": per_test, "retention": ret, "kld": kld,
                    "worst_case_truncation_addon": extra}
    return out


def max_cost(design, tokens, trunc_rate, cap_raised) -> float:
    return max(v["seconds"] for v in cost_seconds(design, tokens, trunc_rate, cap_raised).values())


def trunc_rates(data: dict) -> dict:
    """Mean fraction of prompts (clusters) with finish=length on the compared side, per test, over the comparisons."""
    n, k = defaultdict(int), defaultdict(int)
    for recs in data["recs"].values():
        for r in recs:
            n[r[0]] += 1
            k[r[0]] += bool(r[5] or r[6])
    return {t: k[t] / n[t] for t in n}


def _eval_designs(designs, pool, scenario, sims, workers, synth=None):
    return _map(_power_job, [(d, pool, scenario, sims, SIM_SEED, synth) for d in designs], workers)


def _shortfall(p: dict, include_t: bool) -> float:
    s = max(0.0, POWER_TARGET - p["G1"]) + sum(max(0.0, POWER_TARGET - v) for v in p["G2"].values())
    if include_t:
        s += max(0.0, POWER_TARGET - p["T"])
    return s


def search(data: dict, scenario: str, k: int, sims: int = 300, workers: int = 1, budget: float = TARGET_SECONDS,
           synth: dict | None = None, include_t: bool = True, log=print, max_steps: int = 60) -> dict:
    """Greedy grid search. Start: smallest scale per test whose own G2 power >= target. Then raise the scale that
    cuts the power shortfall (G1, each G2, T) most per second until all gates reach the target."""
    pool = build_pool(data)
    tokens = data["tokens"]
    rates = trunc_rates(data)
    cap = scenario == "B"
    scales = {}
    for t in TESTS:
        chosen = SCALES[-1]
        for s in SCALES:
            d = make_design({**{x: 1.0 for x in TESTS}, t: s}, k)
            d = {"k": k, "scales": d["scales"], "items": {t: d["items"][t]}}
            if _power_job((d, pool, scenario, sims, SIM_SEED, synth))["G2"][t] >= POWER_TARGET:
                chosen = s
                break
        scales[t] = chosen
    design = make_design(scales, k)
    power = _eval_designs([design], pool, scenario, sims, workers, synth)[0]
    steps = 0
    while steps < max_steps and _shortfall(power, include_t) > 0:
        steps += 1
        cands = []
        for t in TESTS:
            i = SCALES.index(design["scales"][t])
            if i + 1 < len(SCALES):
                cands.append(make_design({**design["scales"], t: SCALES[i + 1]}, k))
        if not cands:
            break
        res = _eval_designs(cands, pool, scenario, sims, workers, synth)
        cur = max_cost(design, tokens, rates, cap)
        best = None
        for c, p in zip(cands, res):
            gain = _shortfall(power, include_t) - _shortfall(p, include_t)
            dc = max(1.0, max_cost(c, tokens, rates, cap) - cur)
            score = gain / dc
            if best is None or score > best[0]:
                best = (score, c, p)
        design, power = best[1], best[2]
        log(f"  [{scenario} k={k}] step {steps}: scales {design['scales']} G1 {power['G1']:.2f} "
            f"T {power['T']:.2f} cost {max_cost(design, tokens, rates, cap):.0f} s")
    return {"design": design, "power": power, "cost": max_cost(design, tokens, rates, cap),
            "met": _shortfall(power, include_t) == 0}


# ---------------------------------------------------------------- report
def _synth_tests(data: dict) -> dict:
    """Tests with no observed discordance at all, and their Jeffreys-style floor d = 0.5 / pooled pairs."""
    obs, pairs = defaultdict(int), defaultdict(int)
    for recs in data["recs"].values():
        for r in recs:
            obs[r[0]] += r[3] + r[4]
            pairs[r[0]] += r[2]
    return {t: 0.5 / pairs[t] for t in TESTS if obs[t] <= 1 and pairs[t]}


def run_design(data: dict, sims: int, reps: int, boot_sims: int, workers: int, budget: float, log=print,
               design_d: float | None = None) -> dict:
    ev = cap_evidence(data)
    scenario = "B" if ev["triggered"] else "A"
    floors = _synth_tests(data)
    synth = dict(floors)
    if design_d:
        synth = {t: design_d for t in synth}
    pool = build_pool(data)
    rates = trunc_rates(data)
    log(f"cap rule: {ev['pooled_with_truncation']} of {ev['pooled_discordant']} discordant needle items involve a "
        f"truncated reply ({100 * ev['share']:.0f}%): scenario {scenario} drives the counts; design d {synth}")
    ch = choose_with_synth(data, scenario, sims, workers, budget, synth, log)
    design = ch["selected"]["design"]
    cap = scenario == "B"
    out = {"cap_evidence": ev, "scenario": scenario, "k": ch["k"], "design": design, "choice": ch,
           "synthetic_floor_d": floors, "design_d": design_d, "trunc_rates": rates}
    out["power"] = {}
    for sc in ("A", "B"):
        out["power"][sc] = {"analytic": power_analytic(design, pool, sc, sims=2000, synth=synth)}
        out["power"][sc]["bootstrap"] = power_bootstrap(design, pool, sc, boot_sims, reps, workers, synth)
        log(f"  scenario {sc} done")
    sens = {}
    for t in floors:
        sens[t] = {"floor": floors[t]}
        for d in SENS_D:
            p = power_analytic(design, pool, scenario, sims=1000, synth={**synth, t: d})
            sens[t][f"d={int(d * 100)}%"] = {"G2": p["G2"][t], "G1": p["G1"]}
        sens[t]["floor_G2"] = power_analytic(design, pool, scenario, sims=1000, synth={**synth, t: floors[t]})["G2"][t]
    out["sensitivity"] = sens
    out["cost"] = cost_seconds(design, data["tokens"], rates, cap)
    out["cost_unraised"] = cost_seconds(design, data["tokens"], rates, False)
    out["caps"] = ({"needle": NEW_CAP, "crossfile": NEW_CAP, "contradiction": 8192, "toolcall": None, "codeedit": 8192,
                    "max_context_headroom": NEW_HEADROOM} if cap else
                   {"needle": OLD_CAP, "crossfile": OLD_CAP, "max_context_headroom": profiles.MAX_CONTEXT_HEADROOM})
    return out


def choose_with_synth(data, scenario, sims, workers, budget, synth, log):
    tokens, rates = data["tokens"], trunc_rates(data)
    results = {}
    for k in (3, 2):
        results[k] = search(data, scenario, k, sims, workers, budget, synth=synth, log=log)
    ok = {k: r for k, r in results.items() if r["met"]}
    note = ""
    if ok:
        k = 3 if 3 in ok and (2 not in ok or ok[3]["cost"] <= ok[2]["cost"]) else 2
        sel = ok[k]
        note = (f"k={k}: smallest counts with power >= {POWER_TARGET} for G1, each G2 and T; "
                f"{sel['cost']:.0f} s worst-format estimate vs {budget:.0f} s target.")
        if sel["cost"] > budget:
            note = (f"Time budget binds: the unconstrained design meeting G1, every G2 and T costs {sel['cost']:.0f} s "
                    f"(target {budget:.0f} s). ")
            alt = search(data, scenario, k, sims, workers, budget, synth=synth, include_t=False, log=log)
            note += f"Cheapest design meeting G1 and every G2: {alt['cost']:.0f} s."
            if alt["met"]:
                sel = alt
    else:
        k, sel = 3, results[3]
        note = "Power target not met for every gate within the scale grid; the largest design is reported."
    return {"k": k, "selected": sel, "note": note,
            "per_k": {kk: {"scales": r["design"]["scales"], "cost": r["cost"], "met": r["met"]}
                      for kk, r in results.items()}}


def _pp(x: float) -> str:
    return f"{x:.2f}"


def report_md(data: dict, res: dict, budget: float) -> str:
    d, ev, sc = res["design"], res["cap_evidence"], res["scenario"]
    L = ["# Statistical power of the quality gates and the full2 design",
         "",
         "SIMULATION, not a measurement. The unit is the prompt (cluster). Observed per-prompt records of three "
         "comparisons against the same fp8 run (`2026-11-27-quality-full` legacy NVFP4, `2026-11-28-quality-q3/nvfp4-f6`, "
         "`2026-11-28-k8v4/full-k8v4`) are resampled with replacement and the true effect is forced to 0 by flipping the "
         "sign of each discordant event with p=0.5. Power = P(the gate passes | true effect 0). The three comparisons "
         "share prompts and the fp8 reference, so pooling them treats correlated records as independent; the "
         "power numbers are therefore somewhat optimistic about between-prompt variety.",
         "",
         f"Margins are unchanged: G1 -{report.G1_MARGIN_PP:g} pp (pooled), G2 -{report.G2_MARGIN_PP:g} pp (per test), "
         f"proposed truncation gate T +{TRUNC_MARGIN_PP:g} pp (PROPOSAL, not in the verdict). "
         "Design basis for tests with at most one observed discordant item: per-item discordance d = "
         f"{100 * (res['design_d'] or 0):.0f}% (0 would mean the Jeffreys floor); the floor and d = 2% are reported as sensitivity. "
         "Grid search: analytic cluster-robust one-sided 95% bound. Final check: `stats.paired_cluster_bootstrap`.",
         "", "## Observed discordance", "", table_text(data), "",
         "## Cap rule",
         "",
         f"Discordant needle items that involve a finish=length reply on either side: {ev['pooled_with_truncation']} of "
         f"{ev['pooled_discordant']} ({100 * ev['share']:.0f}%); per comparison "
         + ", ".join(f"{n} {v['with_truncation']}/{v['discordant']}" for n, v in ev["per_comparison"].items())
         + f". Threshold {100 * CAP_TRIGGER_SHARE:.0f}%: " + ("TRIGGERED." if ev["triggered"] else "not triggered."),
         ""]
    if ev["triggered"]:
        L += [f"Decision: `full2` raises `max_tokens` for needle and crossfile from {OLD_CAP} to {NEW_CAP} and the "
              f"profile `max_context_headroom` to {NEW_HEADROOM} (full keeps {profiles.MAX_CONTEXT_HEADROOM}). "
              f"A worst-case reply of {NEW_CAP} tokens decodes in {NEW_CAP / profiles.DECODE_TOK_S:.0f} s at "
              f"{profiles.DECODE_TOK_S:g} tok/s (the speed in `profiles.py`; unmeasured at depth).", ""]
    L += ["## Chosen design", "", res["choice"]["note"], "",
          f"Needles per prompt k = {res['k']} (alternatives: "
          + ", ".join(f"k={kk}: {v['cost']:.0f} s, met={v['met']}" for kk, v in res["choice"]["per_k"].items()) + ").",
          f"Scenario used to choose counts: {sc} ("
          + ("cap raised, truncated clusters take their non-truncated outcome" if sc == "B" else "cap unchanged") + ").",
          "", "| test | " + " | ".join(f"{c // 1024}K" for c in sorted({c for r in d['items'].values() for c in r}))
          + " | prompts | items | scale vs full |", "|---|" + "---|" * (len({c for r in d['items'].values() for c in r}) + 3)]
    ctxs = sorted({c for r in d["items"].values() for c in r})
    for t in TESTS:
        row = d["items"][t]
        n = sum(row.values())
        m = n * (res["k"] if t == "needle" else 1)
        L.append(f"| {t} | " + " | ".join(str(row.get(c, "")) for c in ctxs) + f" | {n} | {m} | {d['scales'][t]:g} |")
    L += ["", "256K needle has no observed data (refused at the old headroom); it is simulated from the 128K "
          "records. Retention (16 at 32K) and kld (4 contexts) stay as in `full`.", "",
          "## Power", "",
          "| gate | " + " | ".join(f"scenario {s} analytic | scenario {s} bootstrap" for s in ("A", "B")) + " |",
          "|---|" + "---|---|" * 2]
    names = [("G1 (pooled, -5 pp)", "G1")] + [(f"G2 {t} (-10 pp)", ("G2", t)) for t in TESTS] + \
            [("joint (G1 and all G2)", "joint"), ("T (+2 pp, proposal)", "T")]
    for label, key in names:
        cells = []
        for s in ("A", "B"):
            for kind in ("analytic", "bootstrap"):
                p = res["power"][s][kind]
                v = p["G2"].get(key[1]) if isinstance(key, tuple) else p[key]
                cells.append("n/a" if v is None else f"{v:.2f}")
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    b = res["power"]["B"]["bootstrap"]
    L += ["", f"Bootstrap check: {b['sims']} simulated datasets x {b['reps']} reps. Analytic: 2000 simulated datasets. "
          "Scenario A: cap unchanged, truncated clusters as observed. Scenario B: cap raised, truncated clusters "
          "take their non-truncated outcome (concordant), so T has no truncation events to detect and passes trivially; "
          "residual truncation at 12,288 tokens is unmeasured.", ""]
    if res["synthetic_floor_d"]:
        L += ["## Zero-discordance tests", "",
              "Tests with at most one observed discordant item use a Jeffreys-style floor d = 0.5 / pooled pairs (per item, random "
              "sign). The harder generators are expected to discriminate more, so d = 2% and 4% are shown as sensitivity.", "",
              "| test | floor d | G2 power at floor | G2 power at d=2% | G2 power at d=4% | G1 power at d=2% | G1 power at d=4% |",
              "|---|---|---|---|---|---|---|"]
        for t, s in res["sensitivity"].items():
            L.append(f"| {t} | {100 * s['floor']:.2f}% | {s['floor_G2']:.2f} | {s['d=2%']['G2']:.2f} | "
                     f"{s['d=4%']['G2']:.2f} | {s['d=2%']['G1']:.2f} | {s['d=4%']['G1']:.2f} |")
        L.append("")
    L += ["## Cost (estimate)", "",
          "Seconds per KV format from the constants in `profiles.py` (prefill 18,800 tok/s, decode 450 tok/s, 0.5 s per "
          "request, 30 s per engine start) and each format's measured mean completion tokens per prompt. Deep-context "
          "speeds are unmeasured. With the cap raised, a worst-case add-on assumes every prompt that truncated at 6,144 "
          "in the old runs now runs to 12,288.", "",
          "| KV format | total s | needle | crossfile | contradiction | toolcall | codeedit | retention | kld | truncation add-on |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for fmt, v in res["cost"].items():
        pt = v["per_test"]
        L.append(f"| {fmt} | {v['seconds']:.0f} | " + " | ".join(f"{pt[t]:.0f}" for t in TESTS)
                 + f" | {v['retention']:.0f} | {v['kld']:.0f} | {v['worst_case_truncation_addon']:.0f} |")
    worst = max(v["seconds"] for v in res["cost"].values())
    L += ["", f"Worst format {worst:.0f} s vs target {budget:.0f} s (2.5 h): "
          + ("within target." if worst <= budget else "ABOVE target.") + " `full` for comparison: 2,350 s fp8 / 2,309 s f6 / "
          "2,405 s k8v4 measured on 452 requests.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- toolcall power (SIMULATION)
TOOLCALL_DIR = "2026-11-28-quality-toolcall"
TOOLCALL_PAIRS = (("fp8 vs k8v4", "rescored/fp8", "rescored/k8v4"),
                  ("fp8 vs nvfp4-f6", "rescored/fp8", "rescored/nvfp4-f6"),
                  ("prefill f16 vs fp8", "rescored/pre-f16", "rescored/pre-fp8"),
                  ("fp8 vs fp8-rerun", "rescored/fp8", "rescored/fp8-rerun"))
TOOLCALL_NS = (60, 100, 150, 200, 250)
TOOLCALL_LOSSES_PP = (0.0, 5.0, 10.0)
TOOLCALL_SIMS = 4000


def toolcall_observed(root: str = RESULTS) -> dict:
    """{label: {"tests": {test: [(m, worse, better, trunc_a, trunc_b)]}}} from the RESCORED toolcall comparisons
    (a = first run, b = second run), one record per prompt (cluster)."""
    out = {}
    for label, ra, rb in TOOLCALL_PAIRS:
        a = report.load_results(os.path.join(root, TOOLCALL_DIR, ra))
        b = report.load_results(os.path.join(root, TOOLCALL_DIR, rb))
        pairs, _ = report.paired_items(a, b)
        by = defaultdict(list)
        for x, y in pairs:
            if x["test"] in TESTS:
                by[(x["test"], x["cluster"])].append((x, y))
        tests = defaultdict(list)
        for (t, _cl), ps in sorted(by.items()):
            d = stats.discordance([(0, x["score"], y["score"]) for x, y in ps])
            tests[t].append((len(ps), d["worse"], d["better"], any(report.truncated(x) for x, _ in ps),
                             any(report.truncated(y) for _, y in ps)))
        out[label] = dict(tests)
    return out


def toolcall_d(obs: dict) -> dict:
    """Per comparison: n, worse, better and d = (worse + better) / n of the toolcall prompts."""
    res = {}
    for label, tests in obs.items():
        recs = tests["toolcall"]
        w, b = sum(r[1] for r in recs), sum(r[2] for r in recs)
        res[label] = {"n": len(recs), "worse": w, "better": b, "d": (w + b) / len(recs)}
    return res


def _toolcall_clusters(n: int, d: float, loss_pp: float, rnd: random.Random) -> list:
    """n single-item clusters. P(discordant) = d; P(worse) - P(better) = loss_pp / 100 (d is raised to the loss when
    the loss is larger than d); at loss 0 each discordant event is worse or better with p = 0.5."""
    loss = loss_pp / 100.0
    de = max(d, loss)
    p_worse = 0.5 + loss / (2 * de) if de else 0.5
    out = []
    for _ in range(n):
        if rnd.random() < de:
            w = rnd.random() < p_worse
            out.append((1, int(w), int(not w), False, False))
        else:
            out.append((1, 0, 0, False, False))
    return out


def toolcall_power_cell(others: dict, d: float, n: int, loss_pp: float, sims: int, seed: int) -> dict:
    """P(G2 toolcall passes), P(G1 passes), same with the other four tests resampled from `others`
    ({test: [rec]}, the observed prompts of that comparison with every discordant event sign-flipped at p=0.5)."""
    rnd = random.Random(seed)
    g1 = g2 = 0
    for _ in range(sims):
        sim = {t: [draw(src[rnd.randrange(len(src))], t, 3, "A", rnd, None) for _ in range(len(src))]
               for t, src in others.items()}
        sim["toolcall"] = _toolcall_clusters(n, d, loss_pp, rnd)
        f = gate_flags(sim)
        g1 += f["G1"]
        g2 += f["G2"]["toolcall"]
    return {"G1_pass": g1 / sims, "G2_pass": g2 / sims}


def toolcall_power(obs: dict | None = None, sims: int = TOOLCALL_SIMS, ns=TOOLCALL_NS,
                   losses=TOOLCALL_LOSSES_PP) -> dict:
    """{label: {"d": {...}, "cells": {(n, loss_pp): cell}}}; deterministic (SIM_SEED)."""
    obs = obs or toolcall_observed()
    dd = toolcall_d(obs)
    res = {}
    for li, (label, tests) in enumerate(obs.items()):
        others = {t: v for t, v in tests.items() if t != "toolcall"}
        cells = {}
        for ni, n in enumerate(ns):
            for ei, loss in enumerate(losses):
                cells[(n, loss)] = toolcall_power_cell(others, dd[label]["d"], n, loss, sims,
                                                       SIM_SEED + 100 * li + 10 * ni + ei)
        res[label] = {"d": dd[label], "cells": cells}
    return res


def toolcall_power_md(res: dict, chosen_n: int, sims: int) -> str:
    ds = [v["d"]["d"] for v in res.values() if v["d"]["d"] > 0]
    L = ["# Toolcall power: v2 (60 prompts) against v3 (SIMULATION)", "",
         "SIMULATION built from the observed results of the RESCORED full2 toolcall comparisons "
         "(results/2026-11-28-quality-toolcall/rescored, produced by FEAT-002). Nothing here ran on a GPU and no new "
         "model run was made. Regenerate with `python3 -m iq.power toolcall-power`.", "",
         "Model: each toolcall item is its own cluster. A discordant pair occurs with probability d (observed "
         "(worse + better) / 60 of the comparison). At true effect 0 each discordant event is worse or better with "
         "p = 0.5. At a true loss of L pp, P(worse) - P(better) = L. The other four accuracy tests keep their full2 "
         f"prompts: the observed prompt records of the same comparison are resampled with replacement (discordant "
         f"events sign-flipped at p = 0.5, so no true effect). Gates as in iq/report.py (G1 lower bound >= -5 pp over "
         f"the pooled items, G2 toolcall lower bound >= -10 pp), analytic cluster-robust bound ({sims} simulated "
         f"datasets per cell, seed {SIM_SEED}). Chosen v3 n = {chosen_n}.", "",
         "## Observed discordance of the toolcall items (rescored)", "",
         "| comparison | items | worse | better | d = (worse + better) / n |", "|---|---|---|---|---|"]
    for label, v in res.items():
        d = v["d"]
        L.append(f"| {label} | {d['n']} | {d['worse']} | {d['better']} | {d['d']:.3f} |")
    L += ["", f"d ranges from {min(ds):.3f} to {max(ds):.3f} over the three real comparisons (the fp8 rerun has d = 0: "
          "the two runs gave identical replies). The d values come from 6 runs over the SAME 60 prompts, so each is "
          "itself uncertain: with 60 prompts, 6 to 11 discordant items are a Poisson-sized sample and the true d of "
          f"v3 (new schemas, {chosen_n} prompts, 256K items) may be higher or lower. Read the power as a range, not a "
          "point.", ""]
    ns = sorted({k[0] for v in res.values() for k in v["cells"]})
    losses = sorted({k[1] for v in res.values() for k in v["cells"]})
    for loss in losses:
        title = {0.0: "true effect 0: P(gate passes) (higher is better)",
                 }.get(loss, f"true toolcall loss {loss:g} pp: P(flagged FAIL) = 1 - P(gate passes)")
        L += [f"## {title}", "", "| comparison | d | " + " | ".join(f"n={n} G2" for n in ns) + " | "
              + " | ".join(f"n={n} G1" for n in ns) + " |", "|---|---|" + "---|" * (2 * len(ns))]
        for label, v in res.items():
            g2 = [v["cells"][(n, loss)]["G2_pass"] for n in ns]
            g1 = [v["cells"][(n, loss)]["G1_pass"] for n in ns]
            f = (lambda x: f"{x:.2f}") if loss == 0.0 else (lambda x: f"{1 - x:.2f}")
            L.append(f"| {label} | {v['d']['d']:.3f} | " + " | ".join(f(x) for x in g2) + " | "
                     + " | ".join(f(x) for x in g1) + " |")
        L.append("")
    L += ["Columns: G2 = the toolcall gate (lower bound >= -10 pp); G1 = the composite over needle, crossfile, "
          "contradiction, toolcall and codeedit with the toolcall count given. n=60 is the full2 toolcall."]
    return "\n".join(L)


# ---------------------------------------------------------------- dry run
def dryrun_text(profile: str, seed: int = 1234) -> str:
    """Resolve and build the plan of `profile` like `run` does (approximate token counter, nothing started), then
    print item counts, prompt-hash counts, the token check and the time estimate (an ESTIMATE from documented speeds)."""
    from types import SimpleNamespace
    from . import runner
    from .tokens import TokenCounter
    a = SimpleNamespace(profile=profile, context=None, tests=None, max_context=None, budget_seconds=None,
                        kv="(any)", seed=seed)
    counter = TokenCounter.approximate("dry run: approximate counter")
    rs = runner.resolve(a)
    cases = runner._chat_cases(rs, a, counter)
    table = runner.prompt_hash_table(cases, rs, a, counter)
    plan = rs["plan"]
    est = profiles.estimate_seconds(plan, profile)
    L = [runner.plan_text(rs, a, table, est, counter), ""]
    worst = max((abs(c.actual_tokens - c.target_tokens) / c.target_tokens for lst in cases.values() for _, c in lst),
                default=0.0)
    L.append(f"prompt token check: {sum(len(v) for v in cases.values())} chat prompts built, largest deviation from "
             f"the target {100 * worst:.2f}% (limit 2.00%, approximate counter)")
    k = profiles.BUILD_OPTS.get(profile, {}).get("needle", {}).get("needles_per_prompt", 8)
    items = {t: sum(row.values()) * (k if t == "needle" else 1) for t, row in plan.items()
             if t in profiles.MANDATORY_ACC}
    L.append("items per test (G1 pool = every item of the five accuracy tests): "
             + ", ".join(f"{t} {n}" for t, n in items.items()) + f"; total {sum(items.values())} "
             f"(minimum for a verdict: {report.VALID_MIN_ITEMS})")
    L.append("prompts (clusters) per test: " + ", ".join(f"{t} {sum(plan[t].values())}" for t in items))
    caps = profiles.MAX_TOKENS_OVERRIDE.get(profile, {})
    L.append("max_tokens: " + ", ".join(f"{t} {min({c.max_tokens for _, c in lst})}" for t, lst in cases.items())
             + (f"  (profile overrides: {caps})" if caps else "") + f"; max-context {rs['max_context']}")
    L += ["", "estimated seconds per test (profile table: prefill 18,800 tok/s, decode 450 tok/s, per-test mean "
          "completion tokens, 0.5 s per request, 30 s per engine start):"]
    for t, row in plan.items():
        if t == "kld":
            continue
        sec = sum(n * (c / profiles.PREFILL_TOK_S + (profiles.answer_tokens(profile, t) if profile in profiles.ESTIMATE_PROFILES
                                                     else profiles.ANSWER_TOKENS) / profiles.DECODE_TOK_S
                       + profiles.OVERHEAD_S) for c, n in row.items())
        L.append(f"  {t:<14} {sec:7.0f} s")
    L.append(f"  total          {est:7.0f} s = {est / 60:.0f} min (target <= {TARGET_SECONDS:.0f} s: "
             + ("within target)" if est <= TARGET_SECONDS else "ABOVE target)"))
    if profile in profiles.ANSWER_TOKENS_BY_PROFILE:
        cal = est * profiles.MEASURED_OVER_ESTIMATE
        L.append(f"  calibrated     {cal:7.0f} s = {cal / 60:.0f} min (ESTIMATE x {profiles.MEASURED_OVER_ESTIMATE}, the "
                 "measured/estimated ratio of the five full2 runs: 2,587 s measured mean over 2,299 s estimated with "
                 f"the same toolcall token rule; per KV format, target about 3,000 s: "
                 + ("within target)" if cal <= 3000 else f"{100 * (cal / 3000 - 1):.0f}% above the 3,000 s target)"))
    try:
        data = load_records()
    except (OSError, KeyError, ValueError):
        data = None
    if data and profile in profiles.ESTIMATE_PROFILES:
        design = {"k": k, "scales": {}, "items": {t: dict(plan[t]) for t in TESTS}}
        toks = data["tokens"]
        if profile in profiles.ANSWER_TOKENS_BY_PROFILE:  # toolcall tokens of the old runs belong to v1, not v3
            toks = {f: dict(v, **profiles.ANSWER_TOKENS_BY_PROFILE[profile]) for f, v in toks.items()}
        cost = cost_seconds(design, toks, trunc_rates(data), True)
        L += ["", "estimated seconds per KV format from each format's measured mean completion tokens per test "
              "(results/2026-11-27-quality-full, 2026-11-28-quality-q3, 2026-11-28-k8v4), including the worst-case "
              "add-on for replies that now run to the raised cap, retention and kld:"]
        for fmt, v in cost.items():
            L.append(f"  {fmt:<8} {v['seconds']:7.0f} s  (truncation add-on {v['worst_case_truncation_addon']:.0f} s)")
        worst_fmt = max(v["seconds"] for v in cost.values())
        L.append(f"  worst format {worst_fmt:.0f} s vs target {TARGET_SECONDS:.0f} s: "
                 + ("within target." if worst_fmt <= TARGET_SECONDS else "ABOVE target."))
    L += ["", "For comparison, `full` measured 2,350 s (fp8), 2,309 s (f6), 2,405 s (k8v4) on 452 requests.",
          "CAVEAT: all figures are estimates. Prefill and decode speeds at 64K to 256K are unmeasured; decode was "
          "173 tok/s at 131K in an earlier run, which would raise the time of the long-context items, and a reply "
          "that runs to the 12,288 cap costs about 27 s at 450 tok/s.",
          f"CLI: `inkling2-quality run --profile {profile}` is accepted (iq/cli.py takes its choices from profiles.PROFILES)."]
    return "\n".join(L)
# ---------------------------------------------------------------- cli
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m iq.power")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table")
    d = sub.add_parser("design")
    d.add_argument("--out", required=True)
    d.add_argument("--sims", type=int, default=300)
    d.add_argument("--boot-sims", type=int, default=400)
    d.add_argument("--reps", type=int, default=1000)
    d.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    d.add_argument("--design-d", type=float, default=DESIGN_D,
                   help="design basis d per item for tests with <= 1 observed discordant item; 0 = Jeffreys floor")
    d.add_argument("--budget", type=float, default=TARGET_SECONDS)
    t = sub.add_parser("toolcall-power")
    t.add_argument("--out", default=os.path.join(RESULTS, TOOLCALL_DIR, "toolcall-power.md"))
    t.add_argument("--sims", type=int, default=TOOLCALL_SIMS)
    t.add_argument("--n", type=int, default=sum(profiles.ITEMS["full3"]["toolcall"].values()),
                   help="the chosen v3 toolcall item count (default: the full3 profile)")
    r = sub.add_parser("dryrun")
    r.add_argument("--profile", default="full2")
    a = ap.parse_args(argv)
    if a.cmd == "table":
        print(table_text(load_records()))
        return 0
    if a.cmd == "dryrun":
        print(dryrun_text(a.profile))
        return 0
    if a.cmd == "toolcall-power":
        ns = tuple(sorted(set(TOOLCALL_NS) | {a.n}))
        text = toolcall_power_md(toolcall_power(sims=a.sims, ns=ns), a.n, a.sims)
        with open(a.out, "w") as f:
            f.write(text + "\n")
        print(text)
        return 0
    data = load_records()
    res = run_design(data, a.sims, a.reps, a.boot_sims, a.workers, a.budget, log=lambda s: print(s, flush=True),
                     design_d=a.design_d)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "power-report.md"), "w") as f:
        f.write(report_md(data, res, a.budget))
    summary = {"note": "SIMULATION built from observed results; see power-report.md",
               "scenario": res["scenario"], "needles_per_prompt": res["k"],
               "items": {t: {str(c): n for c, n in row.items()} for t, row in res["design"]["items"].items()},
               "prompts": {t: sum(row.values()) for t, row in res["design"]["items"].items()},
               "scales_vs_full": res["design"]["scales"], "caps": res["caps"],
               "power": res["power"], "sensitivity": res["sensitivity"],
               "cost_seconds_per_format": {k: v["seconds"] for k, v in res["cost"].items()},
               "cost_detail": res["cost"], "target_seconds": a.budget, "cap_evidence": res["cap_evidence"],
               "choice_note": res["choice"]["note"]}
    with open(os.path.join(a.out, "power-design.json"), "w") as f:
        json.dump(summary, f, indent=1, sort_keys=True)
    print(f"wrote {a.out}/power-report.md and power-design.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
