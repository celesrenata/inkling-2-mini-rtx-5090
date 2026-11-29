"""Pool runs of different seeds into one results file (statistical analysis plan, docs/quality.md, item 3).
  inkling2-quality pool RUN_DIR [RUN_DIR ...] --out POOLED_DIR
Every run must share profile, kv, label/served model and effort, with distinct seeds. Item ids become "s<seed>:<id>".
Clusters: a code-edit item whose metrics carry `task` clusters by task ("codeedit:<task>", correlated across seeds
and contexts); every other item by seed and prompt ("s<seed>:<cluster>"). A seed given twice is refused (reruns
feed only the noise floor)."""
from __future__ import annotations

import json
import os

KEEP_SAME = ("profile", "kv", "label", "served_model", "effort", "model")


class PoolError(Exception):
    pass


def pool(run_dirs: list[str]) -> dict:
    runs = [json.load(open(os.path.join(d, "results.json"))) for d in run_dirs]
    if len(runs) < 2:
        raise PoolError("pool needs at least two runs")
    seeds = [r["run"].get("seed") for r in runs]
    if len(set(seeds)) != len(seeds):
        raise PoolError(f"seeds must be distinct, got {seeds}")
    for k in KEEP_SAME:
        vals = {json.dumps(r["run"].get(k), sort_keys=True) for r in runs}
        if len(vals) > 1:
            raise PoolError(f"runs differ in {k}: {sorted(vals)}")
    if not all(r.get("complete") for r in runs):
        raise PoolError("every pooled run must be complete")
    items = []
    for r, seed in zip(runs, seeds):
        for it in r["items"]:
            x = dict(it, item_id=f"s{seed}:{it['item_id']}")
            task = (it.get("metrics") or {}).get("task")
            x["cluster"] = f"codeedit:{task}" if it["test"] == "codeedit" and task else f"s{seed}:{it['cluster']}"
            items.append(x)
    run = dict(runs[0]["run"], seed=None, pooled_seeds=seeds, pooled_from=[os.path.abspath(d) for d in run_dirs])
    refused = [dict(c, seed=s) if isinstance(c, dict) else [s] + list(c)
               for r, s in zip(runs, seeds) for c in r.get("capacity_refused") or []]
    return {"schema": runs[0].get("schema"), "run": run, "items": items, "capacity_refused": refused, "kld": {},
            "complete": True, "seconds": sum(r.get("seconds") or 0 for r in runs)}


def cmd_pool(a) -> int:
    try:
        out = pool(a.runs)
    except PoolError as e:
        print(f"pool refused: {e}")
        return 2
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "results.json"), "w") as f:
        json.dump(out, f, indent=1)
    n_ce = len({i["cluster"] for i in out["items"] if i["test"] == "codeedit"})
    print(f"pooled {len(a.runs)} runs (seeds {out['run']['pooled_seeds']}): {len(out['items'])} items, "
          f"{len({i['cluster'] for i in out['items']})} clusters ({n_ce} code-edit task clusters) -> {a.out}")
    return 0
