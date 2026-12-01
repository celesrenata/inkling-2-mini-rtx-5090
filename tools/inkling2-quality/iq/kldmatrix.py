"""Same-engine reference matrix for exact KLD (docs/kld-ground-truth.md). One engine binary, one pack, one set of
token streams; only `--kv` and BASALT_NVFP4_WRITER change between runs. Per depth, per format, one engine launch
scores every stream (several corpus seeds) as whole binary rows into one file with a byte-offset index; each
candidate is compared with its references as soon as it finishes, and with --cleanup its rows file is deleted at
once, so disk peaks at (references + 1 candidate) x streams x 2.29 GiB per depth.
Actions: `plan` (estimates only, starts nothing), `run` (needs the GPU and an exact tokenizer), `report` (CPU)."""
from __future__ import annotations
import json
import os
import sys
import time
from . import engine, kldfull, profiles
from .tests import kld
DEFAULT_DEPTHS = "32K,64K,128K,256K,500K"
DEFAULT_SEEDS = (1, 2, 3)
ORDER = ("fp16", "fp16b", "fp8", "nvfp4-legacy", "nvfp4-f6", "nvfp4-f6b", "nvfp4-f6q1", "nvfp4-f6q3", "nvfp4-f6cmp", "nvfp4-f6cmp3", "nvfp4-f6n4", "nvfp4-f6n3", "nvfp4-f6n2", "nvfp4-f6x1", "nvfp4-f6r0", "k8v4", "kivi5")
FORMATS = {
    "fp16": {"kv": "fp16", "env": {}},
    "fp16b": {"kv": "fp16", "env": {}, "streams": 1, "note": "second fp16 launch: determinism, first seed only"},
    "fp8": {"kv": "fp8", "env": {}},
    "nvfp4-legacy": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "legacy"}},
    "nvfp4-f6": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6"}},
    "nvfp4-f6b": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6"}, "note": "second f6 launch: launch-to-launch noise floor"},
    "nvfp4-f6q1": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_X1": "t1"}, "note": "Viper X1, one E2M1 query term"},
    "nvfp4-f6q3": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_X1": "t3"}, "note": "Viper X1, three E2M1 query terms"},
    "nvfp4-f6cmp": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_X1": "cmp"}, "note": "Viper: d1 output flows, X1 compared beside it"},
    "nvfp4-f6cmp3": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_X1": "cmp3"}, "note": "Viper: d1 output flows, three-term X1 compared beside it"},
    "nvfp4-f6n4": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_NOISE": "1e-4"}, "note": "Viper: d1 scores x (1 + 1e-4 * hash noise)"},
    "nvfp4-f6n3": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_NOISE": "1e-3"}, "note": "Viper: d1 scores x (1 + 1e-3 * hash noise)"},
    "nvfp4-f6n2": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_NOISE": "1e-2"}, "note": "Viper: d1 scores x (1 + 1e-2 * hash noise)"},
    "nvfp4-f6x1": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6", "BASALT_ATTN_D_X1": "1"}, "note": "Viper X1: two E2M1 query terms on mxf4nvf4 (experimental)"},
    "nvfp4-f6r0": {"kv": "nvfp4", "env": {"BASALT_NVFP4_WRITER": "f6+r0"}},
    "k8v4": {"kv": "k8v4", "env": {}},
    "kivi5": {"kv": "kivi5", "env": {}},
}
DEFAULT_PAIRS = (("fp16", "fp16b"), ("fp16", "fp8"), ("fp16", "nvfp4-legacy"), ("fp16", "nvfp4-f6"),
                 ("fp16", "nvfp4-f6r0"), ("fp16", "k8v4"), ("fp16", "kivi5"), ("fp8", "nvfp4-legacy"), ("fp8", "nvfp4-f6"),
                 ("fp8", "nvfp4-f6r0"), ("fp8", "k8v4"), ("fp8", "kivi5"))
CANDIDATES = ("fp8", "nvfp4-legacy", "nvfp4-f6", "nvfp4-f6x1", "nvfp4-f6r0", "k8v4", "kivi5")
TARGET_RATIO = 1.10  # KL(P16 || Pcand) <= 1.10 x KL(P16 || P8), same engine
MARGIN = 5120  # --max-context = depth + MARGIN, the same for every format at a depth (as the quality harness does)
# KV pool positions in the 10,248 MiB pool: measured (results/2026-11-28-k8v4/cap1m-*.txt); fp16 is an ESTIMATE
# (twice fp8's bytes per position, nothing measured). Bytes per position over the 8 full visits: 32/16/13/10 KiB.
POOL = {"fp8": (524288, "measured"), "k8v4": (616038, "measured"), "nvfp4": (747110, "measured"),
        "fp16": (262144, "estimate: half of fp8, not measured"),
        "kivi5": (728900, "estimate: 747,110 x 10,240/10,496 B per position, not measured; docs/kv-kivi.md")}
# unmeasured planning figures
ENGINE_START_S = 180.0  # pack load + pool sizing; not measured
PREFILL_TOK_S = ((32768, 19000.0), (65536, 17097.0), (131072, 12074.0), (262144, 7500.0), (524288, 4200.0))
DECODE_BASE_S = 0.0037  # per teacher-forced token incl. a 0.8 MB row write; smoke run decode 450 tok/s
DECODE_ATTN_S_262K = 0.0054  # eight full visits at 262K, fp8 (results/2026-11-28-k8v4/bench-kernel-*.txt)
COMPARE_S_PER_STREAM = 45.0  # CPU, three estimators, 3,072 rows: measured 23 s (warm cache) to 44 s (cold) per stream on the host, synthetic rows
def row_bytes() -> int:
    return kldfull.row_bytes(engine.N_VOCAB)
def stream_bytes(rows: int = kld.TAIL) -> int:
    return rows * row_bytes()
def gib(n: float) -> float:
    return n / 2 ** 30
def prefill_s(depth: int) -> float:
    pts = PREFILL_TOK_S
    rate = pts[0][1] if depth <= pts[0][0] else pts[-1][1]
    for (d0, r0), (d1, r1) in zip(pts, pts[1:]):
        if d0 < depth <= d1:
            rate = r0 + (r1 - r0) * (depth - d0) / (d1 - d0)
    return depth / rate
def stream_seconds(depth: int) -> float:
    return prefill_s(depth) + kld.TAIL * (DECODE_BASE_S + DECODE_ATTN_S_262K * depth / 262144)
def fits(kv: str, depth: int) -> tuple[bool, str]:
    n, how = POOL[kv]
    return depth <= n, f"pool {n} positions ({how})"
def parse_depths(s: str) -> list[int]:
    return sorted(set(profiles.parse_context(s)))
def ctx_for(a, depth: int) -> int:
    """--max-context for every launch at this depth: the same for all formats (override with --max-context)."""
    return getattr(a, "max_context", None) or depth + MARGIN
def paths(out: str, depth: int, label: str) -> dict:
    d = os.path.join(out, str(depth), label)
    return {"dir": d, "rows": os.path.join(d, "rows.bin"), "index": os.path.join(d, "index.json"),
            "log": os.path.join(d, "engine.log")}
def pair_path(out: str, depth: int, ref: str, test: str) -> str:
    return os.path.join(out, "pairs", str(depth), f"{ref}__{test}.json")
def labels_for(pairs) -> list[str]:
    need = {x for p in pairs for x in p}
    return [x for x in ORDER if x in need]
# ------------------------------------------------------------------ plan
def plan(depths: list[int], seeds: list[int], pairs=DEFAULT_PAIRS, determinism_streams: int = 1) -> dict:
    labels = labels_for(pairs)
    rows = []
    tot_s = 0.0
    peak = 0
    for d in depths:
        launches = []
        for lab in labels:
            kv = FORMATS[lab]["kv"]
            n = min(len(seeds), FORMATS[lab].get("streams", len(seeds)), determinism_streams if lab == "fp16b" else 99)
            ok, why = fits(kv, d)
            sec = ENGINE_START_S + (n * stream_seconds(d) if ok else 0.0)
            launches.append({"label": lab, "kv": kv, "streams": n, "fits": ok, "pool": why, "engine_seconds": sec,
                             "disk_bytes": n * stream_bytes() if ok else 0})
            tot_s += sec
        refs = sum(l["disk_bytes"] for l in launches if l["label"] in ("fp16", "fp8"))
        cand = max(l["disk_bytes"] for l in launches if l["label"] not in ("fp16", "fp8"))
        peak = max(peak, refs + cand)
        rows.append({"depth": d, "launches": launches})
    n_pairs = sum(1 for d in depths for r, t in pairs if fits(FORMATS[r]["kv"], d)[0] and fits(FORMATS[t]["kv"], d)[0])
    cmp_s = sum(COMPARE_S_PER_STREAM * (1 if "fp16b" in (r, t) and determinism_streams == 1 else len(seeds))
                for d in depths for r, t in pairs
                if fits(FORMATS[r]["kv"], d)[0] and fits(FORMATS[t]["kv"], d)[0])
    return {"depths": rows, "engine_seconds": tot_s, "compare_seconds": cmp_s, "pairs": n_pairs,
            "peak_disk_bytes_with_cleanup": peak,
            "disk_bytes_without_cleanup": sum(l["disk_bytes"] for r in rows for l in r["launches"])}
def plan_md(pl: dict) -> str:
    out = ["| depth | label | kv | streams | engine s (est.) | rows on disk GiB | pool check |", "|---|---|---|---:|---:|---:|---|"]
    for r in pl["depths"]:
        for l in r["launches"]:
            out.append(f"| {r['depth']} | {l['label']} | {l['kv']} | {l['streams']} | {l['engine_seconds']:.0f} | "
                       f"{gib(l['disk_bytes']):.1f} | {'fits' if l['fits'] else 'WILL BE REFUSED'}: {l['pool']} |")
    out.append("")
    out.append(f"Engine time (estimate, includes {ENGINE_START_S:.0f} s start per launch, unmeasured): "
               f"{pl['engine_seconds'] / 3600:.1f} h. Compare CPU time (estimate): {pl['compare_seconds'] / 3600:.1f} h "
               f"for {pl['pairs']} pair-depths. Disk: peak {gib(pl['peak_disk_bytes_with_cleanup']):.0f} GiB with "
               f"--cleanup, {gib(pl['disk_bytes_without_cleanup']):.0f} GiB without.")
    return "\n".join(out)
# ------------------------------------------------------------------ run
def _load(path: str, default):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default
def get_stream(out: str, counter, depth: int, seed: int) -> dict:
    p = os.path.join(out, "streams", f"stream-{depth}-{seed}.json")
    s = _load(p, None)
    if s is None:
        s = kld.build_stream(depth, seed, counter)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        kldfull.dump_json(s, p)
    return s
def run_label(a, out: str, depth: int, label: str, streams: dict) -> dict:
    """One engine launch for (depth, label). Returns the index {status, streams: {seed: entry}}; resumable."""
    P = paths(out, depth, label)
    idx = _load(P["index"], None)
    if idx and idx.get("status") in ("done", "refused", "start_failed"):
        return idx
    os.makedirs(P["dir"], exist_ok=True)
    spec = FORMATS[label]
    seeds = list(streams)[:min(spec.get("streams", len(streams)), a.determinism_streams if label == "fp16b" else 99)]
    ok, why = fits(spec["kv"], depth)
    if not ok:
        print(f"[{depth} {label}] WARNING: {why} is below the depth; the engine will probably refuse", file=sys.stderr)
    sc = engine.EngineScorer(engine_bin=a.engine_bin, model=a.model, max_context=ctx_for(a, depth), kv=spec["kv"],
                             rows_path=P["rows"], engine_args=a.engine_arg, log_path=P["log"], gpu=a.gpu,
                             env=spec["env"])
    idx = {"label": label, "kv": spec["kv"], "env": spec["env"], "depth": depth, "max_context": ctx_for(a, depth),
           "status": "running", "streams": {}}
    try:
        sc.start()
    except engine.EngineError as e:
        idx.update(status="start_failed", message=str(e), pool=sc.kv_pool())
        kldfull.dump_json(idx, P["index"])
        sc.stop()
        return idx
    idx["pool"] = sc.kv_pool()
    try:
        for seed in seeds:
            s = streams[seed]
            ids_path = os.path.join(out, "streams", f"ids-{depth}-{seed}.json")
            if not os.path.exists(ids_path):
                kldfull.dump_json(s["ids"], ids_path)
            t0 = time.time()
            st, info = sc.score_full(s["ids"], s["first"])
            e = {"ids_path": ids_path, "first": s["first"], "ids_sha256": s["ids_sha256"], "n_tokens": len(s["ids"]),
                 "seconds": round(time.time() - t0, 1)}
            if st == "ok":
                e.update(status="ok", rows_bin=P["rows"], n_vocab=engine.N_VOCAB, **info)
            else:
                e.update(status="capacity_refused", message=info)
            idx["streams"][str(seed)] = e
            print(f"[{depth} {label}] seed {seed}: {e['status']} in {e['seconds']} s")
            kldfull.dump_json(idx, P["index"])
    finally:
        sc.stop()
    idx["status"] = "done" if any(e["status"] == "ok" for e in idx["streams"].values()) else "refused"
    kldfull.dump_json(idx, P["index"])
    return idx
def compare_pair(a, out: str, depth: int, ref: str, test: str, ri: dict, ti: dict) -> None:
    pp = pair_path(out, depth, ref, test)
    if os.path.exists(pp):
        return
    res = {"depth": depth, "ref": ref, "test": test, "streams": {}, "skipped": {}}
    for seed, te in ti["streams"].items():
        re_ = ri["streams"].get(seed)
        if te["status"] != "ok" or not re_ or re_["status"] != "ok":
            res["skipped"][seed] = "capacity_refused or not run: " + str((te if te["status"] != "ok" else re_ or {}).get("message", "missing"))
            continue
        if re_["ids_sha256"] != te["ids_sha256"]:
            raise ValueError(f"{depth} {ref}/{test} seed {seed}: different token streams")
        with open(re_["ids_path"]) as f:
            ids = json.load(f)
        t0 = time.time()
        c = kldfull.compare_rows_files(re_["rows_bin"], te["rows_bin"], re_["n_vocab"], re_["offset"], te["offset"],
                                       re_["n_rows"], tuple(a.estimators), ids=ids, first=re_["first"])
        c["first"], c["copy_rows"], c["seconds"] = re_["first"], kld.COPY, round(time.time() - t0, 1)
        res["streams"][seed] = c
        shown = next(e for e in kldfull.ESTIMATORS if e in c)
        print(f"[{depth} {ref} vs {test}] seed {seed}: {shown} {sum(c[shown]) / len(c[shown]):.6f} ({c['seconds']} s)")
    os.makedirs(os.path.dirname(pp), exist_ok=True)
    kldfull.dump_json(res, pp)
def run(a) -> int:
    from .runner import make_counter
    out = a.out
    os.makedirs(out, exist_ok=True)
    depths, seeds = parse_depths(a.depths), [int(x) for x in a.seeds.split(",")]
    pairs = [tuple(p.split(":")) for p in a.pairs.split(",")] if a.pairs else list(DEFAULT_PAIRS)
    labels = labels_for(pairs)
    free = kldfull.free_bytes(out)
    pl = plan(depths, seeds, pairs, a.determinism_streams)
    need = pl["peak_disk_bytes_with_cleanup"] if a.cleanup else pl["disk_bytes_without_cleanup"]
    print(plan_md(pl))
    if free < need * 1.05:
        print(f"run: free disk {gib(free):.0f} GiB is below the {gib(need):.0f} GiB needed "
              f"({'peak with' if a.cleanup else 'total without'} --cleanup); free space or pass --cleanup", file=sys.stderr)
        return 2
    counter = make_counter(a)
    if getattr(counter, "_tok", None) is None:
        print("run: needs the exact tokenizer (--basalt-root and --model, python with `regex`)", file=sys.stderr)
        return 2
    for depth in depths:
        streams = {s: get_stream(out, counter, depth, s) for s in seeds}
        idxs: dict[str, dict] = {}
        done_pairs: set = set()
        for label in labels:
            idxs[label] = run_label(a, out, depth, label, streams)
            for r, t in pairs:
                if t == label and r in idxs and (r, t) not in done_pairs:
                    compare_pair(a, out, depth, r, t, idxs[r], idxs[t])
                    done_pairs.add((r, t))
            if a.cleanup and label not in ("fp16", "fp8"):
                _drop(out, depth, label, idxs)
        if a.cleanup:
            for label in ("fp16", "fp8"):
                _drop(out, depth, label, idxs)
    print("run: matrix complete; next: `kld-matrix report`")
    return 0
def _drop(out: str, depth: int, label: str, idxs: dict) -> None:
    if label in idxs:
        n = kldfull.remove_rows(paths(out, depth, label)["rows"])
        if n:
            print(f"[{depth} {label}] cleanup: freed {gib(n):.1f} GiB")
# ------------------------------------------------------------------ report
def _rowvals(pair: dict, key: str, region: str | None = None) -> list[list[float]]:
    out = []
    for c in pair["streams"].values():
        v = c[key]
        out.append(v if region is None else (v[:c["copy_rows"]] if region == "copy" else v[c["copy_rows"]:]))
    return out
def report(a) -> int:
    out = a.out
    pairs_dir = os.path.join(out, "pairs")
    found: dict = {}
    for d in sorted(os.listdir(pairs_dir)) if os.path.isdir(pairs_dir) else []:
        for fn in sorted(os.listdir(os.path.join(pairs_dir, d))):
            pr = _load(os.path.join(pairs_dir, d, fn), None)
            if pr:
                found[(int(d), pr["ref"], pr["test"])] = pr
    if not found:
        print("report: no pair results under " + pairs_dir, file=sys.stderr)
        return 2
    depths = sorted({k[0] for k in found})
    reps = a.reps
    lines = ["# KLD ground truth: same-engine matrix", "",
             f"Target: KL(P16||Pcand) <= {TARGET_RATIO:.2f} x KL(P16||P8), same engine. Interval: 95%, two-stage bootstrap "
             f"({reps} reps): streams, then 64-row blocks inside each stream. Rows are the last 3,072 of each stream "
             "(1,536 copy tail, 1,536 unseen tail).", ""]
    js: dict = {"target_ratio": TARGET_RATIO, "rows": [], "ratios": []}
    est_names = [e for e in kldfull.ESTIMATORS if all(e in p["streams"][next(iter(p["streams"]))] for p in found.values() if p["streams"])]
    for d in depths:
        lines += [f"## depth {d}", "",
                  "| ref | test | streams | " + " | ".join(f"{e} mean [95% CI]" for e in est_names) + " | top-1 agree | per-stream exact |",
                  "|---|---|---:|" + "---|" * (len(est_names) + 2)]
        for (dd, r, t), pr in sorted(found.items()):
            if dd != d:
                continue
            if not pr["streams"]:
                lines.append(f"| {r} | {t} | 0 | " + " | ".join("n/a" for _ in est_names) + " | n/a | skipped: " +
                             "; ".join(f"seed {k}: {v}" for k, v in pr["skipped"].items())[:200] + " |")
                continue
            cells, rec = [], {"depth": d, "ref": r, "test": t, "n_streams": len(pr["streams"])}
            for e in est_names:
                b = kldfull.cluster_bootstrap(_rowvals(pr, e), reps=reps)
                cells.append(f"{b['point']:.6f} [{b['lo']:.6f}, {b['hi']:.6f}]")
                rec[e] = {k: b[k] for k in ("point", "lo", "hi", "per_stream")}
            t1 = kldfull.cluster_bootstrap(_rowvals(pr, "top1"), reps=reps)
            rec["top1"] = t1["point"]
            for reg in ("copy", "unseen"):
                rec[f"exact_{reg}"] = kldfull.cluster_bootstrap(_rowvals(pr, "exact", reg), reps=min(reps, 2000))["point"] if "exact" in est_names else None
            per = ", ".join(f"{x:.6f}" for x in rec.get("exact", {}).get("per_stream", []))
            lines.append(f"| {r} | {t} | {rec['n_streams']} | " + " | ".join(cells) + f" | {t1['point'] * 100:.2f}% | {per} |")
            js["rows"].append(rec)
        skipped = [(r, t, pr["skipped"]) for (dd, r, t), pr in sorted(found.items()) if dd == d and pr["skipped"]]
        for r, t, sk in skipped:
            lines.append(f"\nskipped {r} vs {t}: " + "; ".join(f"seed {k}: {v}" for k, v in sk.items()))
        lines.append("")
    if "exact" in est_names:
        lines += [f"## Ratio to fp8 (KL(P16||Pcand) / KL(P16||P8), exact, target <= {TARGET_RATIO:.2f})", "",
                  "| depth | candidate | ratio [95% CI] | upper95 | per-stream ratios | verdict |", "|---|---|---|---:|---|---|"]
        for d in depths + ["all"]:
            for cand in ("nvfp4-legacy", "nvfp4-f6", "nvfp4-f6r0", "k8v4", "kivi5"):
                keyc = [(dd, "fp16", cand) for dd in depths if d == "all" or dd == d]
                num, den = [], []
                for k in keyc:
                    k8 = (k[0], "fp16", "fp8")
                    if k in found and k8 in found:
                        pn, pd = found[k], found[k8]
                        for seed in pn["streams"]:
                            if seed in pd["streams"]:
                                num.append(pn["streams"][seed]["exact"])
                                den.append(pd["streams"][seed]["exact"])
                if not num:
                    continue
                b = kldfull.cluster_bootstrap(num, den, reps=reps)
                if b["upper95"] <= TARGET_RATIO:
                    v = "meets target (upper95 within)"
                elif b["point"] <= TARGET_RATIO:
                    v = "point estimate meets, not established"
                else:
                    v = "misses target"
                lines.append(f"| {d} | {cand} | {b['point']:.3f} [{b['lo']:.3f}, {b['hi']:.3f}] | {b['upper95']:.3f} | "
                             + ", ".join(f"{x:.3f}" for x in b["per_stream"]) + f" | {v} |")
                js["ratios"].append({"depth": d, "candidate": cand, **{k: b[k] for k in ("point", "lo", "hi", "upper95", "per_stream")}, "verdict": v})
        lines.append("")
    refused = []
    for d in depths:
        for label in ORDER:
            ix = _load(paths(out, d, label)["index"], None)
            if ix and (ix["status"] != "done" or any(e["status"] != "ok" for e in ix["streams"].values())):
                refused.append(f"- depth {d}, {label}: {ix['status']}; pool {ix.get('pool')}; " + "; ".join(
                    f"seed {s}: {e.get('message', e['status'])}" for s, e in ix["streams"].items() if e["status"] != "ok")
                    + (" " + ix.get("message", "")))
    if refused:
        lines += ["## capacity_refused / start failures (recorded, not hidden)", ""] + refused + [""]
    md = "\n".join(lines)
    print(md)
    with open(os.path.join(out, "report.md"), "w") as f:
        f.write(md)
    kldfull.dump_json(js, os.path.join(out, "report.json"))
    return 0
def main(a) -> int:
    if a.action == "plan":
        pairs = [tuple(p.split(":")) for p in a.pairs.split(",")] if a.pairs else list(DEFAULT_PAIRS)
        print(plan_md(plan(parse_depths(a.depths), [int(x) for x in a.seeds.split(",")], pairs, a.determinism_streams)))
        return 0
    return {"run": run, "report": report}[a.action](a)
