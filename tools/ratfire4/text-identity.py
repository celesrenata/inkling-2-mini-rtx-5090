#!/usr/bin/env python3
"""Compare the kept texts of two inkling2-load runs request by request (agent, turn): identical, or the first
differing character. usage: text-identity.py <requests.jsonl A> <requests.jsonl B>"""
import json, sys
def load(p):
    return {(r["agent"], r["turn"]): r for r in map(json.loads, open(p))}
a, b = load(sys.argv[1]), load(sys.argv[2])
same = 0
for k in sorted(a):
    x, y = a[k], b.get(k)
    if y is None:
        continue
    tx, ty = x["text"] or "", y["text"] or ""
    pre = next((i for i, (p, q) in enumerate(zip(tx, ty)) if p != q), min(len(tx), len(ty)))
    same += tx == ty
    print(k, "prompt", x["prompt_tokens"], y["prompt_tokens"], "cached", x["cached_tokens"], y["cached_tokens"],
          "identical" if tx == ty else f"diverge at char {pre} of {len(tx)}/{len(ty)}")
print("identical", same, "of", len(a))
