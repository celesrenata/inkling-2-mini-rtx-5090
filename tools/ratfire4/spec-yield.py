#!/usr/bin/env python3
"""RATFIRE Stampede P2: speculative statistics and offline proposal-policy model from --draft-log traces (patch 0039).
Definitions (one verification window of one slot):
  T rows verified = 1 fed token + T-1 proposed drafts.  a = accepted drafts (the accepted prefix, 0..T-1).
  committed target tokens = a + 1 (a drafts + one target token: the correction at the first rejection, or the bonus
  token when all T-1 were accepted).  chance[j] = the drafter's own confidence for draft j+1, known at proposal time.
Lookup windows (suffix proposals, flag sfx) are counted apart; they carry no drafter confidences.
Counterfactuals use only proposal-time information. Truncating a linear draft at T' <= T is exact: the first T'-1
drafts' verdicts do not depend on later drafts, so committed' = min(a, T'-1) + 1. Extending past T is not observed and
is not evaluated. Cost per window: cost(T) = c0 + c1 * T rows (fit per trace on solo windows' verify time; batch
windows: rows are summed over the slots of one window and cost is per window, see --cost).
usage: spec-yield.py [--c0 MS --c1 MS] tag=trace.draft ..."""
import sys, collections, math

def windows(path):
    for p, kind in ((path, "W"), (path + ".batch", "B")):
        try:
            f = open(p)
        except FileNotFoundError:
            continue
        for line in f:
            x = line.split()
            if not x or x[0] != kind:
                continue
            if kind == "W":
                T, a, sfx = int(x[1]), int(x[2]), int(x[3])
                ms = float(x[5]); ch = [float(v) for v in x[7:7 + max(T - 1, 0)]] if len(x) > 7 else []
                yield dict(kind="solo", key=None, T=T, a=a, sfx=sfx, ms=ms, ch=ch)
            else:
                T, a, sfx = int(x[3]), int(x[4]), int(x[5])
                ch = [float(v) for v in x[7:7 + max(T - 1, 0)]]
                yield dict(kind="batch", key=x[1], T=T, a=a, sfx=sfx, ms=None, ch=ch)

def fit(ws):
    pts = [(w["T"], w["ms"]) for w in ws if w["ms"] and w["ms"] > 0]
    if len(pts) < 20:
        return None
    n = len(pts); mx = sum(t for t, _ in pts) / n; my = sum(m for _, m in pts) / n
    vx = sum((t - mx) ** 2 for t, _ in pts)
    if vx == 0:
        return None
    c1 = sum((t - mx) * (m - my) for t, m in pts) / vx
    return my - c1 * mx, c1

def truncate_rows(ch, tau):
    """rows a policy verifies: stop proposing once the product of confidences falls below tau (proposal-time only)."""
    p, k = 1.0, 0
    for c in ch:
        p *= c
        if p < tau:
            break
        k += 1
    return 1 + k

def analyse(tag, path, c0c1):
    ws = [w for w in windows(path) if w["T"] >= 1]
    if not ws:
        print(f"{tag}: no windows"); return
    for kind in ("solo", "batch"):
        K = [w for w in ws if w["kind"] == kind]
        if not K:
            continue
        D = [w for w in K if not w["sfx"] and w["T"] > 1 and len(w["ch"]) == w["T"] - 1]
        L = [w for w in K if w["sfx"]]
        prop = sum(w["T"] - 1 for w in D); acc = sum(w["a"] for w in D)
        rows = sum(w["T"] for w in K); comm = sum(w["a"] + 1 for w in K)
        print(f"== {tag} [{kind}] windows {len(K)} (drafter {len(D)}, lookup {len(L)}, depth-1 {sum(1 for w in K if w['T'] == 1)})")
        print(f"   verified rows {rows}, committed {comm} ({comm / rows:.3f}/row, {comm / len(K):.2f}/window); drafter: proposed {prop}, "
              f"accepted {acc} (aggregate {acc / max(prop, 1):.3f}), accepted prefix mean {acc / max(len(D), 1):.2f}")
        reach = collections.Counter(); keep = collections.Counter(); offer = collections.Counter()
        for w in D:
            for j in range(1, w["T"]):
                offer[j] += 1
                if w["a"] >= j - 1: reach[j] += 1
                if w["a"] >= j: keep[j] += 1
        print("   P(accept j | reached j):", " ".join(f"{j}:{keep[j] / reach[j]:.2f}" for j in range(1, 8) if reach[j] >= 20))
        hist = collections.Counter(w["a"] for w in D)
        print("   accepted prefix length a:", " ".join(f"{k}:{hist[k] / len(D):.2f}" for k in sorted(hist)))
        # calibration: drafter confidence vs empirical acceptance at reached positions
        bins = [0, .3, .5, .7, .8, .9, .95, .99, 1.01]; cb = collections.defaultdict(lambda: [0, 0, 0.0])
        for w in D:
            for j in range(1, w["T"]):
                if w["a"] < j - 1: break
                c = w["ch"][j - 1]
                b = next(i for i in range(len(bins) - 1) if c < bins[i + 1])
                cb[b][0] += 1; cb[b][1] += w["a"] >= j; cb[b][2] += c
        print("   calibration (conf bin: n, mean conf -> accepted):", "; ".join(
            f"[{bins[b]:.2f},{min(bins[b + 1], 1):.2f}) {v[0]}: {v[2] / v[0]:.2f}->{v[1] / v[0]:.2f}" for b, v in sorted(cb.items()) if v[0] >= 10))
        # early vs late rejection
        rej = [w for w in D if w["a"] < w["T"] - 1]
        if rej:
            print(f"   rejected windows {len(rej) / len(D):.2f}: first draft rejected {sum(1 for w in rej if w['a'] == 0) / len(rej):.2f} of them; "
                  f"full acceptance {1 - len(rej) / len(D):.2f}")
        # cost model and policies
        cf = c0c1 or (fit(K) if kind == "solo" else None)
        if cf is None:
            continue
        c0, c1 = cf
        def yield_of(rows_fn):
            r = c = cost = 0
            for w in K:
                t = rows_fn(w)
                r += t; c += min(w["a"], t - 1) + 1; cost += c0 + c1 * t
            return c, r, cost
        base = yield_of(lambda w: w["T"])
        print(f"   cost model ms/window = {c0:.3f} + {c1:.3f} x rows; current: {base[0] / base[2]:.4f} committed/ms ({base[0] / len(K):.2f} per window)")
        for tau in (0.5, 0.3, 0.2, 0.1, 0.05):
            y = yield_of(lambda w: w["T"] if w["sfx"] or not w["ch"] else truncate_rows(w["ch"], tau))
            print(f"     truncate at prod(conf) < {tau:<4}: rows {y[1] / base[1]:.3f}x, committed {y[0] / base[0]:.3f}x, yield {y[0] / y[2] / (base[0] / base[2]):.3f}x")
        y = yield_of(lambda w: min(w["T"], w["a"] + 2) if not w["sfx"] else w["T"])
        print(f"     oracle truncation (verify a+1 drafts, upper bound of any truncation): yield {y[0] / y[2] / (base[0] / base[2]):.3f}x")

def main(argv):
    c0c1 = None
    if len(argv) > 3 and argv[1] == "--c0":
        c0c1 = (float(argv[2]), float(argv[4])); argv = argv[:1] + argv[5:]
    for a in argv[1:]:
        tag, path = a.split("=", 1)
        analyse(tag, path, c0c1)

if __name__ == "__main__":
    main(sys.argv)
