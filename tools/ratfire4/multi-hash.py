#!/usr/bin/env python3
"""N concurrent fixed-text greedy conversations (synthetic, deterministic prompts): prints each reply's hash, so two engine
settings that should give the same bits can be compared in batch windows. usage: multi-hash.py N TOKENS MAXTOK [URL]"""
import hashlib, json, random, sys, threading, time, urllib.request
N, A, OUT = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
URL = sys.argv[4] if len(sys.argv) > 4 else "http://127.0.0.1:18177"
def text(seed, tokens):
    r = random.Random(seed)
    words = ["alpha", "beta", "gamma", "delta", "stack", "queue", "heap", "node", "edge", "graph", "tree", "hash"]
    out, n = [], 0
    while n < tokens * 3.8:
        w = f"{r.choice(words)}{r.randrange(10**6)}"
        out.append(w); n += len(w) + 1
    return " ".join(out)
res = [None] * N
def run(i):
    msgs = [{"role": "system", "content": "You are a terse assistant."},
            {"role": "user", "content": f"Write a short Python function that sorts these words.\n{text(50 + i, A)}"}]
    body = json.dumps({"model": "inkling-2-mini", "messages": msgs, "max_tokens": OUT, "temperature": 0, "reasoning_effort": "low"}).encode()
    t = time.time()
    d = json.load(urllib.request.urlopen(urllib.request.Request(URL + "/v1/chat/completions", body, {"content-type": "application/json"}), timeout=3000))
    m = d["choices"][0]["message"]
    s = (m.get("content") or "") + "|" + (m.get("reasoning_content") or "")
    res[i] = (time.time() - t, hashlib.sha256(s.encode()).hexdigest()[:12], d["usage"]["completion_tokens"])
ts = [threading.Thread(target=run, args=(i,)) for i in range(N)]
[t.start() for t in ts]; [t.join() for t in ts]
print("hashes", " ".join(f"{h}:{n}" for _, h, n in res))
