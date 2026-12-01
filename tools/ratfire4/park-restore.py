#!/usr/bin/env python3
"""Park/restore probe (RATFIRE Stampede P0.1), greedy.
Conversation A's turn 1 decodes OUT1 tokens; DELAY s after it starts, N filler conversations of F tokens arrive, so A sits
in a batch slot and is parked by KV-pool pressure (cap the pool with --vram-reserve-mib). Then A's turn 2 (its turn-1
prompt + answer + a question) decodes OUT2 tokens. With N=0 the same two turns run with nothing in between: the
uninterrupted reference. Prints wall times, cached tokens and a hash of turn 2's text (same hash = same continuation).
The server log carries the restore verdict. Prompt text is synthetic; nothing private is logged.
DELAY < 0: the fillers start after turn 1 has finished.
usage: park-restore.py A_TOKENS F_TOKENS N DELAY [OUT1=256] [OUT2=128] [URL] [SEED=1]"""
import hashlib, json, random, sys, threading, time, urllib.request

A, F, N, DELAY = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
OUT1 = int(sys.argv[5]) if len(sys.argv) > 5 else 256
OUT2 = int(sys.argv[6]) if len(sys.argv) > 6 else 128
URL = sys.argv[7] if len(sys.argv) > 7 else "http://127.0.0.1:18177"
SEED = int(sys.argv[8]) if len(sys.argv) > 8 else 1
CPT = 3.8   # chars a token for this synthetic text (measured: 130000 x 2.997 chars gave 102625 tokens)

def text(seed, tokens):
    r = random.Random(seed)
    words = ["alpha", "beta", "gamma", "delta", "stack", "queue", "heap", "node", "edge", "graph", "tree", "hash"]
    out, n = [], 0
    while n < tokens * CPT:
        w = f"{r.choice(words)}{r.randrange(10**6)}"
        out.append(w); n += len(w) + 1
    return " ".join(out)

def ask(msgs, max_tokens):
    body = json.dumps({"model": "inkling-2-mini", "messages": msgs, "max_tokens": max_tokens, "temperature": 0}).encode()
    t = time.time()
    r = urllib.request.urlopen(urllib.request.Request(URL + "/v1/chat/completions", body, {"content-type": "application/json"}), timeout=3000)
    d = json.load(r)
    m = d["choices"][0]["message"]
    return time.time() - t, (m.get("content") or "") + "|" + (m.get("reasoning_content") or ""), d.get("usage", {})

sysmsg = {"role": "system", "content": "You are a terse assistant. Answer in one short paragraph."}
base = [sysmsg, {"role": "user", "content": "Here are notes; list three repeated words.\n" + text(SEED, A)}]
out = {}
def turn1():
    out["t1"] = ask(base, OUT1)
th = threading.Thread(target=turn1); th.start()
res = [None] * N
def run(i):
    res[i] = ask([{"role": "user", "content": "Other notes.\n" + text(1000 + SEED * 10 + i, F)}], 8)
ts = [threading.Thread(target=run, args=(i,)) for i in range(N)]
if DELAY < 0:
    th.join()   # turn 1 alone: its batching is the same as the reference's
elif N:
    time.sleep(DELAY)
t0 = time.time()
[t.start() for t in ts]; [t.join() for t in ts]; th.join()
t1, a1, u1 = out["t1"]
print(f"A turn1  {t1:7.2f}s prompt={u1.get('prompt_tokens')} cached={u1.get('prompt_tokens_details', {}).get('cached_tokens')}", flush=True)
if N:
    print(f"fillers  {time.time() - t0:7.2f}s x{N}", flush=True)
answer, thought = a1.split("|", 1)
turn2 = base + [{"role": "assistant", "content": answer, "reasoning_content": thought}, {"role": "user", "content": "Now name one more."}]
t2, a2, u2 = ask(turn2, OUT2)
h = hashlib.sha256(a2.encode()).hexdigest()[:16]
print(f"A turn2  {t2:7.2f}s prompt={u2.get('prompt_tokens')} cached={u2.get('prompt_tokens_details', {}).get('cached_tokens')} "
      f"turn1-hash={hashlib.sha256(a1.encode()).hexdigest()[:16]} turn2-hash={h} chars={len(a2)}", flush=True)
