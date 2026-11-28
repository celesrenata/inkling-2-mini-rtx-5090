"""Statistics, stdlib only: paired cluster bootstrap, exact conditional binomial, block bootstrap, power."""
from __future__ import annotations

import math
import random
from collections import defaultdict

BOOT_REPS = 10_000
BOOT_SEED = 20261127
ROW_BLOCK = 64


def _pct(sorted_vals: list[float], q: float) -> float:
    """Linear-interpolated percentile, q in [0,1]."""
    if not sorted_vals:
        return float("nan")
    x = q * (len(sorted_vals) - 1)
    lo = int(math.floor(x))
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (x - lo)


def paired_cluster_bootstrap(pairs, reps: int = BOOT_REPS, seed: int = BOOT_SEED) -> dict:
    """pairs: iterable of (cluster, score_a, score_b). Delta = mean(b) - mean(a) in percentage points, items
    pooled, clusters (prompts) resampled with replacement. `lower` is the one-sided 95% lower bound (5th
    percentile), `upper` the one-sided 95% upper bound (95th)."""
    clusters: dict = defaultdict(lambda: [0.0, 0])
    for c, a, b in pairs:
        s = clusters[c]
        s[0] += b - a
        s[1] += 1
    cl = list(clusters.values())
    n_items = sum(c[1] for c in cl)
    if not cl:
        return {"n_items": 0, "n_clusters": 0, "delta_pp": float("nan"), "lower": float("nan"),
                "upper": float("nan"), "reps": reps}
    point = 100.0 * sum(c[0] for c in cl) / n_items
    rnd = random.Random(seed)
    k = len(cl)
    dist = []
    for _ in range(reps):
        s = n = 0
        for _ in range(k):
            c = cl[rnd.randrange(k)]
            s += c[0]
            n += c[1]
        dist.append(100.0 * s / n)
    dist.sort()
    return {"n_items": n_items, "n_clusters": k, "delta_pp": point, "lower": _pct(dist, 0.05),
            "upper": _pct(dist, 0.95), "reps": reps}


def exact_binomial(worse: int, better: int) -> dict:
    """Conditional (McNemar-style) exact test on discordant pairs: `worse` = pairs where b < a, `better` =
    b > a. Under no difference each discordant pair is worse with p=0.5. p_loss is one-sided P(X >= worse)."""
    n = worse + better
    if n == 0:
        return {"discordant": 0, "worse": 0, "better": 0, "p_loss": 1.0, "p_two_sided": 1.0}

    def tail(k: int) -> float:  # P(X >= k)
        return sum(math.comb(n, i) for i in range(k, n + 1)) / 2.0 ** n

    p_loss = tail(worse)
    p_two = min(1.0, 2.0 * min(p_loss, sum(math.comb(n, i) for i in range(0, worse + 1)) / 2.0 ** n))
    return {"discordant": n, "worse": worse, "better": better, "p_loss": p_loss, "p_two_sided": p_two}


def discordance(pairs) -> dict:
    """Counts of pairs with b < a (worse), b > a (better) and the discordant fraction."""
    w = bt = n = 0
    for _, a, b in pairs:
        n += 1
        w += b < a
        bt += b > a
    return {"n": n, "worse": w, "better": bt, "discordant_frac": (w + bt) / n if n else float("nan")}


def block_bootstrap(values, block: int = ROW_BLOCK, reps: int = BOOT_REPS, seed: int = BOOT_SEED) -> dict:
    """Mean of a row metric with a bootstrap over blocks of `block` consecutive rows (rows are correlated).
    Returns mean and a two-sided 95% interval plus the one-sided 95% upper bound."""
    v = list(values)
    if not v:
        return {"n": 0, "mean": float("nan"), "lo": float("nan"), "hi": float("nan"), "upper95": float("nan")}
    blocks = [(sum(v[i:i + block]), len(v[i:i + block])) for i in range(0, len(v), block)]
    rnd = random.Random(seed)
    k = len(blocks)
    dist = []
    for _ in range(reps):
        s = n = 0
        for _ in range(k):
            b = blocks[rnd.randrange(k)]
            s += b[0]
            n += b[1]
        dist.append(s / n)
    dist.sort()
    return {"n": len(v), "mean": sum(v) / len(v), "lo": _pct(dist, 0.025), "hi": _pct(dist, 0.975),
            "upper95": _pct(dist, 0.95)}


def _phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


Z95 = 1.6448536269514722


def power(n: int, discordance_frac: float, margin: float, losses=(0, 1, 2, 3, 4, 5, 6, 8)) -> list[dict]:
    """Normal approximation for a paired difference of binary items: SE = sqrt(d/n) (fraction), gate passes when
    estimate - 1.645*SE >= -margin. For each true loss (pp) give P(pass) and P(flagged FAIL)."""
    se = math.sqrt(discordance_frac / n)
    rows = []
    for loss in losses:
        z = (-margin / 100.0 + Z95 * se + loss / 100.0) / se
        p_pass = 1.0 - _phi(z)
        rows.append({"true_loss_pp": loss, "p_pass": p_pass, "p_fail": 1.0 - p_pass})
    return [{"se_pp": 100 * se, "bound_offset_pp": 100 * Z95 * se, **r} for r in rows]
