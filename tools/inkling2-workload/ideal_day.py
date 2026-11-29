import json, hashlib
R = "/home/celes/inkling-workload-private/replay-1125/replay.jsonl"
recs = sorted((json.loads(l) for l in open(R)), key=lambda r: r["ts"] or "")
seen = set()      # hash chains of message prefixes seen so far (whole messages; a lower bound on char-level reuse)
tot = ideal = 0
rin = rcr = 0
tools_seen = set()
for r in recs:
    h = hashlib.sha256(json.dumps([t["function"]["name"] for t in r["tools"]]).encode()).hexdigest()
    chain, n, best = h, 0, 0
    sizes = [len(m.get("content") or "") + len(json.dumps(m.get("tool_calls") or [])) for m in r["messages"]]
    for m, s in zip(r["messages"], sizes):
        chain = hashlib.sha256((chain + json.dumps(m, sort_keys=True)).encode()).hexdigest()
        n += s
        if chain in seen:
            best = n
        seen.add(chain)
    tot += sum(sizes); ideal += best
    rin += r["recorded"]["input_tokens"] or 0; rcr += r["recorded"].get("cache_read") or 0
print(f"day requests {len(recs)}: ideal whole-message exact-prefix reuse {ideal / tot:.3f} (lower bound, chars); "
      f"Qwen recorded {rcr / rin:.3f}")
