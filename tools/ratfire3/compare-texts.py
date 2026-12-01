#!/usr/bin/env python3
"""Reply identity between two inkling2-load runs of the same --run-id (texts kept), cell by cell, plus foreign canaries and
errors. Requests are matched by (cell, agent, turn) when present, else by order. Usage: compare-texts.py A_DIR B_DIR"""
import json
import sys
from pathlib import Path


def load(d):
    out = {}
    for f in sorted(Path(d).rglob("requests.jsonl")):
        cell = f.parent.name
        for i, line in enumerate(open(f)):
            r = json.loads(line)
            key = (cell, r.get("agent", r.get("agent_id")), r.get("turn", i))
            out[key] = r
    return out


def text(r):
    for k in ("text", "reply", "content", "output_text"):
        if r.get(k):
            return r[k]
    return None


a, b = load(sys.argv[1]), load(sys.argv[2])
cells = {}
for k in sorted(set(a) & set(b), key=str):
    ta, tb = text(a[k]), text(b[k])
    c = cells.setdefault(k[0], [0, 0, 0, 0])
    c[0] += 1
    if ta is not None and ta == tb:
        c[1] += 1
    c[2] += int(bool(a[k].get("foreign_secrets") or b[k].get("foreign_secrets")))
    c[3] += int(not a[k].get("ok", True) or not b[k].get("ok", True))
for cell, (n, same, leak, err) in sorted(cells.items()):
    print(f"{cell:28s} {same}/{n} identical, foreign canaries {leak}, errors {err}")
