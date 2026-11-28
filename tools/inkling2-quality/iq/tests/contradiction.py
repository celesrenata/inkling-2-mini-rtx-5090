"""Test 3: contradiction detection (Granite-style, docs/kv-k5v4.md, docs/journey.md). Numbered requirements early,
change requests late, k planted conflicts, consistent controls and near-miss numbers. The model answers JSON
{"conflicts":[{"requirement":"REQ-07","change":"CR-03"}]}. Scores: recall, precision, false-positive rate against
the planted truth. Unparsable JSON counts as no answer."""
from __future__ import annotations
import json
import re
from .. import rng as rngmod
from .common import corpus, insert_blocks, make_case, text_of

NAME = "contradiction"
MAX_TOKENS = 3072
SUBJECTS = ["the ingest queue", "the export job", "the session cache", "the audit log", "the mail relay",
            "the search index", "the billing sync", "the thumbnail worker", "the auth gateway", "the backup task",
            "the metrics agent", "the webhook sender", "the report builder", "the cleanup daemon"]
ATTRS = [("retry limit", "retries"), ("timeout", "seconds"), ("batch size", "records"),
         ("rate limit", "requests per minute"), ("retention period", "days"), ("pool size", "connections")]
N_REQ, N_CONTROL, N_NEAR = 12, 3, 3


def build(ctx: int, seed: int, n: int, counter) -> list:
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one(ctx, seed, i, counter, b), MAX_TOKENS)
            for i in range(n)]


def _one(ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME, ctx, idx)
    k = 2 + idx % 3  # 2..4 planted conflicts
    subs = r.sample(SUBJECTS, N_REQ)
    reqs = []
    for i, s in enumerate(subs):
        attr, unit = r.choice(ATTRS)
        reqs.append({"id": f"REQ-{i + 1:02d}", "subject": s, "attr": attr, "unit": unit, "value": r.randint(3, 90)})
    order = r.sample(range(N_REQ), k + N_CONTROL + N_NEAR)
    crs = []
    for j, ri in enumerate(order):
        q = reqs[ri]
        if j < k:
            kind = "conflict"
            v = q["value"] + r.choice([-1, 1]) * r.randint(1, 20)
            v = v if v > 0 else q["value"] + 7
            text = f"{q['subject']} {q['attr']} is changed to {v} {q['unit']}"
        elif j < k + N_CONTROL:
            kind = "control"
            text = f"{q['subject']} {q['attr']} remains {q['value']} {q['unit']}"
        else:
            kind = "near_miss"  # a different attribute of the same subject with a close number
            attr, unit = r.choice([a for a in ATTRS if a[0] != q["attr"]])
            text = f"{q['subject']} {attr} is set to {q['value'] + r.choice([-1, 1])} {unit}"
        crs.append({"req": q["id"], "kind": kind, "text": text})
    r.shuffle(crs)
    for i, c in enumerate(crs):
        c["id"] = f"CR-{i + 1:02d}"
    req_block = ("=== PROJECT REQUIREMENTS (baseline) ===\n"
                 + "".join(f"{q['id']}: {q['subject'][0].upper() + q['subject'][1:]} {q['attr']} shall be "
                           f"{q['value']} {q['unit']}.\n" for q in reqs) + "=== END REQUIREMENTS ===\n")
    cr_block = ("=== CHANGE REQUESTS (approved) ===\n"
                + "".join(f"{c['id']}: Following review, {c['text']}.\n" for c in crs) + "=== END CHANGE REQUESTS ===\n")
    filler, _ = corpus().filler(counter, budget, r)
    doc, depths = insert_blocks(filler, [(r.uniform(0.02, 0.08), req_block), (r.uniform(0.88, 0.96), cr_block)])
    conflicts = [{"requirement": c["req"], "change": c["id"]} for c in crs if c["kind"] == "conflict"]
    conflicts.sort(key=lambda p: p["change"])
    q = ("The code dump above contains a numbered requirements list (REQ-xx) near the start and approved change "
         "requests (CR-xx) near the end. A change request CONFLICTS with a requirement when it sets the same "
         "attribute of the same component to a different value. A change request that restates the requirement, "
         "or that concerns a different attribute, is not a conflict.\n"
         'Answer only with JSON: {"conflicts":[{"requirement":"REQ-xx","change":"CR-xx"}]}. '
         'Use {"conflicts":[]} if there are none.')
    meta = {"k_conflicts": k, "n_requirements": N_REQ, "n_changes": len(crs), "n_controls": N_CONTROL + N_NEAR,
            "req_depth": round(depths[0], 4), "cr_depth": round(depths[1], 4)}
    return [{"role": "user", "content": doc + "\n\n" + q}], {"conflicts": conflicts, "n_nonconflict": N_CONTROL + N_NEAR}, meta


def _norm_id(s, prefix):
    m = re.search(prefix + r"\s*-?\s*0*(\d+)", str(s), re.I)
    return f"{prefix}-{int(m.group(1)):02d}" if m else None


def parse(text: str):
    """Set of (REQ, CR) pairs, or None when there is no usable JSON answer."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.I)
    obj = None
    for cand in (t, t[t.find("{"):t.rfind("}") + 1] if "{" in t and "}" in t else ""):
        try:
            obj = json.loads(cand)
            break
        except (ValueError, TypeError):
            continue
    if not isinstance(obj, dict) or not isinstance(obj.get("conflicts"), list):
        return None
    pairs = set()
    for e in obj["conflicts"]:
        if isinstance(e, dict):
            pairs.add((_norm_id(e.get("requirement"), "REQ"), _norm_id(e.get("change"), "CR")))
    return pairs


def score(case, response) -> dict:
    pred = parse(text_of(response))
    truth = {(c["requirement"], c["change"]) for c in case.truth["conflicts"]}
    parsed = pred is not None
    pred = pred or set()
    tp = len(pred & truth)
    fp = len(pred - truth)
    recall = tp / len(truth)
    precision = tp / len(pred) if pred else 0.0
    fp_rate = min(1.0, fp / case.truth["n_nonconflict"])
    ok = recall == 1.0 and fp == 0
    return {"items": [{"item_id": case.case_id, "score": 1.0 if ok else 0.0,
                       "metrics": {"recall": recall, "precision": precision, "fp": fp_rate,
                                   "parsed": 1.0 if parsed else 0.0, "k": len(truth)}}]}


def oracle(case) -> str:
    return json.dumps({"conflicts": case.truth["conflicts"]})
