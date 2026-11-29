"""`split-power`: cluster-variance power for the qualification and holdout splits. ESTIMATE only: a normal-approximation
calculation from the archived fp8-vs-compressed-KV results (power.load_records), not Qwen data. For a gate on K
clusters the standard error of the pooled paired difference is SE = sqrt(V0 / K), V0 the per-cluster variance at true
effect 0 (ratio estimator, d_i = better - worse per cluster, m_i items). P(pass) at an adverse true effect e (pp) is
Phi((margin - e) / SE - Z95), the convention of stats.power. CPU only; reads results/ only."""
from __future__ import annotations
import math
from . import power, profiles, report, splits, stats

Z80 = 0.8416212335729143
LOSSES_PP = (0.0, 1.0, 2.0, 3.0, 5.0, 8.0, 10.0)
G1_TESTS = profiles.MANDATORY_ACC


def _phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def cluster_stats(rows: list) -> dict:
    """rows = [(m, d)] (d = better - worse items of the cluster). V0 = mean(d^2) / mbar^2: the per-cluster variance
    of the paired difference at true effect 0. icc/deff from the item-level variance (w + b) / M."""
    k = len(rows)
    if not k:
        return {"k": 0, "mbar": 0.0, "v0": 0.0, "delta_pp": 0.0, "icc": None, "deff": None}
    big_m = sum(m for m, _ in rows)
    mbar = big_m / k
    v0 = sum(d * d for _, d in rows) / k / (mbar * mbar)
    delta = sum(d for _, d in rows) / big_m
    out = {"k": k, "mbar": mbar, "v0": v0, "delta_pp": 100 * delta, "icc": None, "deff": None}
    item_var = sum(abs(d) for _, d in rows) / big_m  # E[x^2] for x in {-1, 0, 1} when each cluster has |d| events
    if item_var > 0:
        # cluster-mean variance at effect 0 is mean((d/m)^2); deff = mbar * that / item_var = 1 + (mbar - 1) icc
        varc = sum((d / m) ** 2 for m, d in rows) / k
        out["deff"] = mbar * varc / item_var
        if mbar > 1:
            out["icc"] = (out["deff"] - 1.0) / (mbar - 1.0)
    return out


def se_pp(v0: float, k: int) -> float:
    return 100.0 * math.sqrt(v0 / k) if k else float("inf")


def p_pass(v0: float, k: int, margin_pp: float, effect_pp: float) -> float:
    se = se_pp(v0, k)
    if se == 0:
        return 1.0 if effect_pp <= margin_pp else 0.0
    return _phi((margin_pp - effect_pp) / se - stats.Z95)


def clusters_needed(v0: float, margin_pp: float) -> int:
    """Smallest K with P(pass) >= 80% at true effect 0: K = V0 (Z95 + Z80)^2 / margin^2 (margin as a fraction)."""
    return math.ceil(v0 * (stats.Z95 + Z80) ** 2 / (margin_pp / 100.0) ** 2) if v0 > 0 else 1


def gate_rows(recs: list, mult: float = 1.0) -> dict:
    """{gate: cluster_stats + margin_pp} from records (test, ctx, m, worse, better, trunc_a, trunc_b)."""
    by_test = {t: [(r[2], r[4] - r[3]) for r in recs if r[0] == t] for t in G1_TESTS}
    out = {"G1 (pooled)": (report.G1_MARGIN_PP, [x for t in G1_TESTS for x in by_test[t]])}
    for t in G1_TESTS:
        out[f"G2 {t}"] = (report.G2_MARGIN_PP, by_test[t])
    out["T (truncation)"] = (report.TRUNC_MARGIN_PP, [(1, float(r[6]) - float(r[5])) for r in recs if r[0] in G1_TESTS])
    # S has no archived per-item semantic metric: the toolcall score discordance stands in for it
    out["S (toolcall score proxy)"] = (report.SEM_MARGIN_PP, by_test["toolcall"])
    res = {}
    for g, (margin, rows) in out.items():
        s = cluster_stats(rows)
        s["floored"] = s["v0"] == 0 and s["k"] > 0
        if s["floored"]:  # no archived discordance: the design basis of power.py (d per item, one item per cluster)
            s["v0"] = power.DESIGN_D / s["mbar"]
        s["v0"] *= mult
        if g.startswith("G1"):  # a pooled mix of cluster sizes has no meaningful ICC
            s["icc"] = s["deff"] = None
        s["margin_pp"] = margin
        res[g] = s
    return res


def cluster_counts(profile: str = "full3") -> dict:
    items = profiles.ITEMS[profile]
    c = {t: sum(items[t].values()) for t in G1_TESTS}
    return {"G1 (pooled)": sum(c.values()), **{f"G2 {t}": c[t] for t in G1_TESTS}, "T (truncation)": sum(c.values()),
            "S (toolcall score proxy)": c["toolcall"]}


def report_md(data: dict, mult: float = 1.0, profile: str = "full3") -> str:
    recs = [r for rs in data["recs"].values() for r in rs]
    rows = gate_rows(recs, mult)
    counts = cluster_counts(profile)
    nq, nh = len(splits.seeds("qualification")), len(splits.seeds("holdout"))
    L = ["# split-power: cluster-variance power for the splits (ESTIMATE)", "",
         "ESTIMATE, not a measurement and not Qwen data. Normal approximation computed from the archived fp8 vs "
         f"compressed-KV results ({', '.join(data['recs'])}; one shared fp8 reference, so the three comparisons are "
         f"not independent). {len(recs)} cluster records pooled. Variance multiplier {mult:g}.", "",
         "Per gate: SE = sqrt(V0 / K) with V0 the per-cluster variance of the paired difference at true effect 0 "
         "(ratio estimator), P(pass) = Phi((margin - e) / SE - 1.645) for an adverse true effect e. A gate with no archived "
         f"discordant item gets the design floor d = {power.DESIGN_D} per item from power.py, marked (floor). Gate S has no "
         "archived semantic metric; the toolcall score discordance is a proxy. Code-edit tasks repeat across seeds, so "
         "the multi-seed columns overstate independent clusters for code-edit (not modelled).", "",
         "## Observed cluster variance", "",
         "| gate | margin pp | archived clusters K | mean items per cluster | V0 | SE at archived K (pp) | ICC | design effect |",
         "|---|---|---|---|---|---|---|---|"]
    for g, s in rows.items():
        icc = "n/a" if s["icc"] is None else f"{s['icc']:.3f}"
        deff = "n/a" if s["deff"] is None else f"{s['deff']:.2f}"
        L.append(f"| {g} | {s['margin_pp']:g} | {s['k']} | {s['mbar']:.2f} | {s['v0']:.4f}{' (floor)' if s['floored'] else ''} | "
                 f"{se_pp(s['v0'], s['k']):.2f} | {icc} | {deff} |")
    L += ["", f"## Clusters needed for 80% power to pass at true effect 0, against the {profile} cluster count", "",
          "| gate | clusters needed K80 | clusters in one run | seeds for K80 |", "|---|---|---|---|"]
    for g, s in rows.items():
        need, have = clusters_needed(s["v0"], s["margin_pp"]), counts[g]
        L.append(f"| {g} | {need} | {have} | {need / have:.1f} |")
    for name, ns in (("qualification", nq), ("holdout", nh)):
        L += ["", f"## P(pass) vs true adverse effect, {name} split ({ns} seeds; one run = {profile} counts, "
              f"all seeds pooled = {ns}x)", "",
              "| gate | K (1 seed) | " + " | ".join(f"e={e:g}pp" for e in LOSSES_PP) + f" | K ({ns} seeds) | "
              + " | ".join(f"e={e:g}pp" for e in LOSSES_PP) + " |",
              "|---|---|" + "---|" * (2 * len(LOSSES_PP) + 1)]
        for g, s in rows.items():
            k1 = counts[g]
            p1 = " | ".join(f"{p_pass(s['v0'], k1, s['margin_pp'], e):.2f}" for e in LOSSES_PP)
            pn = " | ".join(f"{p_pass(s['v0'], k1 * ns, s['margin_pp'], e):.2f}" for e in LOSSES_PP)
            L.append(f"| {g} | {k1} | {p1} | {k1 * ns} | {pn} |")
    L += ["", "Splits are not repository-disjoint (two repositories); a third repository set is OPEN.", ""]
    return "\n".join(L)


def main(a) -> int:
    text = report_md(power.load_records(), a.discordance_mult)
    if a.out:
        import os
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w") as f:
            f.write(text)
        print(f"wrote {a.out}")
    else:
        print(text)
    return 0
