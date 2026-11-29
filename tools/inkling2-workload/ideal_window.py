import json, datetime as dt, sys
R = "/home/celes/inkling-workload-private/replay-1125/replay.jsonl"
O = sys.argv[1]
recs = {json.loads(l)["id"]: json.loads(l) for l in open(R)}
rows = [json.loads(l) for l in open(f"{O}/requests.jsonl")]
win = sorted((recs[r["id"]] for r in rows), key=lambda r: r["ts"])
def flat(r):
    return [(m["role"], m.get("content") or "", json.dumps(m.get("tool_calls") or [])) for m in r["messages"]]
seen, tot, ideal, ideal_lru = [], 0, 0, 0
first_user = {}
for r in win:
    f = flat(r); L = sum(len(c) + len(t) for _, c, t in f)
    best = 0
    for g in seen:
        k = 0; n = 0
        for a, b in zip(f, g):
            if a != b:
                # partial message match: common char prefix of the differing message
                ca, cb = a[1], b[1]
                j = 0
                while j < min(len(ca), len(cb)) and ca[j] == cb[j]: j += 1
                n += j if a[0] == b[0] else 0
                break
            n += len(a[1]) + len(a[2]); k += 1
        best = max(best, n)
    tot += L; ideal += best
    key = f[1][1][:200] if len(f) > 1 else f[0][1][:200]
    first_user.setdefault(key, 0); first_user[key] += 1
    seen.append(f)
print(f"requests {len(win)}  ideal prefix reuse (chars, any earlier request) {ideal / tot:.3f}")
print(f"distinct conversations (first user message) {len(first_user)}; largest {sorted(first_user.values())[-5:]}")
