#!/usr/bin/env python3
"""RATFIRE Stampede P2: exact offline replay of batch depth policies on a fixed-depth exploration trace.
The exploration run verifies every slot's full DSpark block (BASALT_BATCH_SPEC_MIN=7), so for any policy that verifies
k <= 7 drafts of a slot from proposal-time confidences, the committed tokens are exactly min(a, k) + 1.
Window cost: duration between consecutive batch windows (B-line ms stamps) fitted as c0 + c1*rows + c2*slots on the
exploration run and an adaptive run together (rows vary in the adaptive run). The policy changes only rows, so the
fitted cost turns a policy's rows into time. Calibrated policies map confidence -> accepted rate by bins fitted on the
even windows and evaluated on the odd ones.
usage: spec-policy.py <explore.draft.batch> <adaptive.draft.batch>"""
import sys, collections

def batches(path):
    w = collections.OrderedDict()
    for line in open(path):
        x = line.split()
        if not x or x[0] != "B":
            continue
        T, a, sfx = int(x[3]), int(x[4]), int(x[5])
        w.setdefault(int(x[1]), []).append(dict(T=T, a=a, sfx=sfx, ch=[float(v) for v in x[7:7 + T - 1]]))
    return list(w.items())

def fit_cost(*traces):
    pts = []
    for tr in traces:
        for (t0, s0), (t1, _) in zip(tr, tr[1:]):
            d = t1 - t0
            if 0 < d < 80:   # consecutive windows of one busy stretch (longer: prompt chunks, idle)
                pts.append((sum(s["T"] for s in s0), len(s0), d))
    # least squares for d = c0 + c1*rows + c2*slots
    import itertools
    n = len(pts)
    X = [(1.0, r, s) for r, s, _ in pts]; Y = [d for _, _, d in pts]
    A = [[sum(X[k][i] * X[k][j] for k in range(n)) for j in range(3)] for i in range(3)]
    b = [sum(X[k][i] * Y[k] for k in range(n)) for i in range(3)]
    for i in range(3):   # Gauss-Jordan
        p = A[i][i]
        for j in range(3): A[i][j] /= p
        b[i] /= p
        for r in range(3):
            if r != i:
                f = A[r][i]
                for j in range(3): A[r][j] -= f * A[i][j]
                b[r] -= f * b[i]
    return b, n

def rows_for(ch, theta, kmin, kmax, cal=None):
    p, k = 1.0, 0
    for j, c in enumerate(ch[:kmax]):
        q = cal(c) if cal else c
        p *= q
        if p > theta or k < kmin:
            k += 1
        else:
            break
    return k

def evaluate(tr, cost, policy):
    c0, c1, c2 = cost
    comm = rows = t = 0
    for _, slots in tr:
        r_w = 0
        for s in slots:
            k = s["T"] - 1 if s["sfx"] else policy(s["ch"])
            k = min(k, s["T"] - 1)
            r_w += 1 + k
            comm += min(s["a"], k) + 1
        rows += r_w
        t += c0 + c1 * r_w + c2 * len(slots)
    return comm, rows, t

def calibrator(tr):
    bins = [0, .3, .5, .7, .8, .9, .95, .98, .99, .999, 1.01]
    n = collections.Counter(); k = collections.Counter()
    for _, slots in tr:
        for s in slots:
            if s["sfx"]: continue
            for j, c in enumerate(s["ch"]):
                if s["a"] < j: break   # not reached
                b = next(i for i in range(len(bins) - 1) if c < bins[i + 1])
                n[b] += 1; k[b] += s["a"] > j
    rate = {b: k[b] / n[b] for b in n if n[b] >= 10}
    def cal(c):
        b = next(i for i in range(len(bins) - 1) if c < bins[i + 1])
        return rate.get(b, c)
    return cal

def main(explore, adaptive):
    ex, ad = batches(explore), batches(adaptive)
    cost, n = fit_cost(ex, ad)
    print(f"batch window cost fit on {n} windows: {cost[0]:.2f} ms + {cost[1]:.3f} ms/row + {cost[2]:.2f} ms/slot")
    ad_c, ad_r, _ = evaluate(ad, cost, lambda ch: 99)
    ad_t = sum(cost[0] + cost[1] * sum(s["T"] for s in sl) + cost[2] * len(sl) for _, sl in ad)
    print(f"adaptive run (current rule, as run): {ad_c / len(ad):.2f} committed/window, {ad_r / len(ad):.1f} rows/window, {ad_c / ad_t:.3f} committed/ms (modelled)")
    train = [w for i, w in enumerate(ex) if i % 2 == 0]; test = [w for i, w in enumerate(ex) if i % 2 == 1]
    cal = calibrator(train)
    full = evaluate(test, cost, lambda ch: 7)
    print(f"explore (test half), all 7 drafts: {full[0] / len(test):.2f} committed/window, {full[1] / len(test):.1f} rows/window, {full[0] / full[2]:.3f} committed/ms")
    best = None
    for name, cl in (("raw conf", None), ("calibrated", cal)):
        for kmin in (0, 1, 2):
            for theta in (0.7, 0.5, 0.4, 0.3, 0.2, 0.1, 0.05):
                c, r, t = evaluate(test, cost, lambda ch: rows_for(ch, theta, kmin, 7, cl))
                y = c / t
                if best is None or y > best[0]: best = (y, name, kmin, theta)
                if theta in (0.5, 0.3, 0.1) or kmin == 1:
                    print(f"  {name:10s} min {kmin} theta {theta:<4}: {c / len(test):.2f} committed/window, {r / len(test):.1f} rows/window, {y:.3f} committed/ms ({y / (full[0] / full[2]):.3f}x all-7)")
    print(f"best on test half: {best[1]} min {best[2]} theta {best[3]}: {best[0]:.3f} committed/ms")
    # oracle: each slot verifies exactly its accepted drafts + 1 (upper bound for any depth policy over this block)
    o = evaluate(test, cost, None.__class__ and (lambda ch: 7))
    oc = orr = ot = 0
    for _, slots in test:
        rw = sum(1 + (min(s["a"] + 1, s["T"] - 1) if not s["sfx"] else s["T"] - 1) for s in slots)
        oc += sum(s["a"] + 1 for s in slots); orr += rw; ot += cost[0] + cost[1] * rw + cost[2] * len(slots)
    print(f"oracle depth (verify a+1 of 7): {oc / ot:.3f} committed/ms; perfect drafter (all 7 kept): {sum(8 * len(sl) for _, sl in test) / sum(cost[0] + cost[1] * 8 * len(sl) + cost[2] * len(sl) for _, sl in test):.3f} committed/ms")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
