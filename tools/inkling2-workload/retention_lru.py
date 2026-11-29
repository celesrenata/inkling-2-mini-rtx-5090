import json, hashlib
from collections import OrderedDict
R = "/home/celes/inkling-workload-private/replay-1125/replay.jsonl"
recs = sorted((json.loads(l) for l in open(R)), key=lambda r: r["ts"] or "")
prep = []
for r in recs:
    h = hashlib.sha256(json.dumps([t["function"]["name"] for t in r["tools"]]).encode()).hexdigest()
    chains, n, cum = [], 0, []
    for m in r["messages"]:
        h = hashlib.sha256((h + json.dumps(m, sort_keys=True)).encode()).hexdigest()
        n += len(m.get("content") or "") + len(json.dumps(m.get("tool_calls") or []))
        chains.append(h); cum.append(n)
    prep.append((chains, cum, n))
tot = sum(p[2] for p in prep)
print("K  reuse(whole-message exact prefix, chars)")
for K in (1, 2, 4, 6, 8, 12, 16, 32, 64, 10**9):
    lru = OrderedDict()   # entry id -> set of chain hashes (one entry per request = one checkpointed conversation state)
    idx = {}              # chain hash -> set of entry ids holding it
    got = 0
    for i, (chains, cum, n) in enumerate(prep):
        best, hit = 0, None
        for c, s in zip(chains, cum):
            if c in idx and idx[c]:
                best, hit = s, next(iter(idx[c]))
        got += best
        if hit is not None:
            lru.move_to_end(hit)
        lru[i] = set(chains)
        for c in chains:
            idx.setdefault(c, set()).add(i)
        while len(lru) > K:
            old, cs = lru.popitem(last=False)
            for c in cs:
                idx[c].discard(old)
    print(f"{K if K < 10**9 else 'inf':>4}  {got / tot:.3f}")
