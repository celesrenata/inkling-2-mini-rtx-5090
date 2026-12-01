#!/usr/bin/env python3
"""RATFIRE Stampede P1.1: wall-clock attribution of an nsys sqlite export (kernels traced per graph node).
Summed kernel time overlaps (graph branches run on many streams), so this does not add kernel durations. It sweeps the
timeline and, at each instant, splits the elapsed time equally among the kernels running then ("share"): the shares of
all categories add up to the busy union, i.e. wall-clock GPU-busy time. "solo" is time when only that category runs
(a lower bound of its critical-path part). Idle is span minus busy union.
Windows: kernels a graph launch ran (same correlationId, graphId set) form one window (decode / verify / batch window);
kernels outside graphs are eager work (prompt chunks, setup). A window holding prompt kernels is "interleaved".
usage: prof-critical.py <file.sqlite> [label]"""
import re, sqlite3, sys
from collections import defaultdict

CATS = [
    ("expert_gate_up", r"^gate_up_kernel$"),
    ("expert_down", r"^down_kernel$"),
    ("expert_route", r"^(router_|expert_read_ahead|expert_prefetch|moe_combine|sort_|plan_blocks|stage_to_ring)"),
    ("dense_q8", r"^(native_q8p_chain|mul_mat_q|native_quantize_q8_1|f32_rows_dot)"),
    ("prompt_gemm", r"^(gemm_kernel_256|gemm_128x128|gemm_64x64|quantize_f16_kernel|quantize_kernel)"),
    ("attn_prompt", r"^(attn_prompt|attn_prepare_kernel|attn_gate_q8_planes_prompt)"),
    ("attn_decode", r"^(attn_nvfp4|attn_mma|attn_combine|decode_mma|decode_merge|attn_int8|attn_fp8)"),
    ("drafter", r"^(wgemm|norm_pack|block_inputs|attn_qk_prepare|head_|markov_|bf16_f32_mmvf|pack_kernel|draft)"),
    ("sampler", r"^(sampler_|finish_rows|logits_)"),
    ("glue", r"."),
]
PROMPT = re.compile(r"_prompt|^gemm_kernel_256|^gemm_128x128|^gemm_64x64|^attn_prompt")

def cat(name):
    for c, rx in CATS:
        if re.search(rx, name):
            return c
    return "glue"

def sweep(ks):
    """ks: list of (start, end, category). Returns busy union, share by category, solo by category."""
    ev = []
    for i, (s, e, c) in enumerate(ks):
        ev.append((s, 1, i)); ev.append((e, -1, i))
    ev.sort()
    active, share, solo = {}, defaultdict(float), defaultdict(float)
    busy, last = 0, None
    for t, kind, i in ev:
        if last is not None and active and t > last:
            dt = t - last
            busy += dt
            cs = defaultdict(int)
            for j in active:
                cs[ks[j][2]] += 1
            n = len(active)
            for c, m in cs.items():
                share[c] += dt * m / n
            if len(cs) == 1:
                solo[next(iter(cs))] += dt
        if kind == 1:
            active[i] = 1
        else:
            active.pop(i, None)
        last = t
    return busy, share, solo

def report(title, ks, span):
    if not ks:
        return
    busy, share, solo = sweep(ks)
    summed = sum(e - s for s, e, _ in ks)
    print(f"  {title}: span {span / 1e6:.1f} ms, busy {busy / 1e6:.1f} ms ({100 * busy / max(span, 1):.0f}%), idle {(span - busy) / 1e6:.1f} ms, "
          f"summed kernels {summed / 1e6:.1f} ms (overlap x{summed / max(busy, 1):.2f})")
    for c, _ in CATS:
        if share[c] > 0:
            print(f"    {c:15s} share {share[c] / 1e6:8.1f} ms {100 * share[c] / busy:5.1f}%   solo {solo[c] / 1e6:7.1f} ms")

def main(path, label):
    db = sqlite3.connect(path)
    names = dict(db.execute("select id, value from StringIds"))
    rows = db.execute("select start, end, shortName, graphId, correlationId from CUPTI_ACTIVITY_KIND_KERNEL order by start").fetchall()
    t0, t1 = rows[0][0], max(r[1] for r in rows)
    win = defaultdict(list)
    eager = []
    for s, e, n, g, corr in rows:
        nm = names[n]
        (win[corr] if g else eager).append((s, e, nm))
    print(f"== {label}: capture {(t1 - t0) / 1e9:.2f} s, kernels {len(rows)}, graph windows {len(win)}")
    allk = [(s, e, cat(nm)) for s, e, nm in sum(win.values(), []) + eager]
    report("whole capture", allk, t1 - t0)
    kinds = defaultdict(list)
    for corr, ks in win.items():
        has_exp = any(nm == "gate_up_kernel" for _, _, nm in ks)
        has_prompt = any(PROMPT.search(nm) for _, _, nm in ks)
        kind = "interleaved" if has_prompt else "verify/decode" if has_exp else "other-graph"
        kinds[kind].append(ks)
    for kind, wl in sorted(kinds.items()):
        spans = sorted(max(e for _, e, _ in ks) - min(s for s, _, _ in ks) for ks in wl)
        tot = sum(spans)
        ks = [(s, e, cat(nm)) for w in wl for s, e, nm in w]
        print(f"  [{kind}] windows {len(wl)}, window wall median {spans[len(spans) // 2] / 1e3:.0f} us, p90 {spans[int(len(spans) * 0.9)] / 1e3:.0f} us, total {tot / 1e6:.1f} ms")
        report(f"{kind} windows (span = sum of window walls)", ks, tot)
    if eager:
        es = sorted(eager)
        ks = [(s, e, cat(nm)) for s, e, nm in es]
        busy, _, _ = sweep(ks)
        report("eager (outside graphs; prompt chunks)", ks, busy)
    # gaps between consecutive graph windows (host / scheduling time between windows)
    starts = sorted((min(s for s, _, _ in ks), max(e for _, e, _ in ks)) for ks in win.values())
    gaps = [b[0] - a[1] for a, b in zip(starts, starts[1:]) if b[0] > a[1]]
    if gaps:
        g = sorted(gaps)
        print(f"  between graph windows: {len(g)} gaps, median {g[len(g) // 2] / 1e3:.0f} us, p90 {g[int(len(g) * 0.9)] / 1e3:.0f} us, "
              f"sum {sum(g) / 1e6:.1f} ms (includes prompt chunks and host pauses)")


def eager_windows(path, gap_us=300):
    """Eager kernels clustered into windows (a gap over gap_us ends one): wall incl. internal gaps vs busy."""
    db = sqlite3.connect(path)
    names = dict(db.execute("select id, value from StringIds"))
    rows = db.execute("select start, end, shortName from CUPTI_ACTIVITY_KIND_KERNEL where graphId is null or graphId = 0 order by start").fetchall()
    out, cur = [], []
    for s, e, n in rows:
        if cur and s - max(x[1] for x in cur[-50:]) > gap_us * 1000:
            out.append(cur); cur = []
        cur.append((s, e, names[n]))
    if cur: out.append(cur)
    res = []
    for w in out:
        if not any(nm == "gate_up_kernel" for _, _, nm in w):
            continue
        wall = max(e for _, e, _ in w) - w[0][0]
        busy, _, _ = sweep([(s, e, "x") for s, e, _ in w])
        prompt = any(PROMPT.search(nm) for _, _, nm in w)
        res.append((wall, busy, prompt, len(w)))
    for kind in (False, True):
        r = [x for x in res if x[2] == kind]
        if not r: continue
        walls = sorted(x[0] for x in r)
        print(f"  eager {'prompt' if kind else 'decode'} windows {len(r)}: wall median {walls[len(walls)//2]/1e3:.0f} us, total wall {sum(walls)/1e6:.1f} ms, "
              f"busy {sum(x[1] for x in r)/1e6:.1f} ms ({100*sum(x[1] for x in r)/max(1,sum(walls)):.0f}% of wall), kernels/window {sum(x[3] for x in r)/len(r):.0f}")

def end_attribution(path):
    """Verify/decode windows, each instant given to the kernel that finishes next (PDL dependents start early and wait in
    griddepcontrol.wait; on a dependency chain the next finisher is the kernel doing the work)."""
    db = sqlite3.connect(path)
    names = dict(db.execute("select id, value from StringIds"))
    rows = db.execute("select start, end, shortName, correlationId from CUPTI_ACTIVITY_KIND_KERNEL where graphId is not null and graphId != 0").fetchall()
    win = defaultdict(list)
    for s, e, n, corr in rows:
        win[corr].append((s, e, names[n]))
    share = defaultdict(float); total = 0
    for ks in win.values():
        if not any(nm == "gate_up_kernel" for _, _, nm in ks) or any(PROMPT.search(nm) for _, _, nm in ks):
            continue
        ks.sort(key=lambda x: x[1])
        t = min(s for s, _, _ in ks)
        for s, e, nm in ks:
            if e > t:
                share[cat(nm) if cat(nm) != "glue" else "glue:" + nm] += e - max(t, s)
                t = e
        total += max(e for _, e, _ in ks) - min(s for s, _, _ in ks)
    print(f"  end-attributed verify windows: total {total / 1e6:.1f} ms")
    agg = defaultdict(float)
    for k, v in share.items(): agg[k.split(":")[0]] += v
    for k, v in sorted(agg.items(), key=lambda x: -x[1]): print(f"    {k:15s} {100 * v / total:5.1f}%")
    gl = sorted(((k, v) for k, v in share.items() if k.startswith("glue:")), key=lambda x: -x[1])[:8]
    print("    glue kernels:", ", ".join(f"{k[5:]} {100 * v / total:.1f}%" for k, v in gl))

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "--end":
        end_attribution(sys.argv[1])
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])
        eager_windows(sys.argv[1])
