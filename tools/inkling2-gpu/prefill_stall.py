#!/usr/bin/env python3
"""Does a long prefill stall the other slots' decoding (ws-b gap G1)? Hypothesis: while one slot reads a ~120K-token
prompt, the decoding slots stop producing tokens for about the prefill's duration.

  prefill_stall.py http://127.0.0.1:PORT [--long-chars 360000] [--decoders 3]

Starts N streaming requests with short prompts and long answers, waits until they decode steadily, then sends one
long-prompt request. Reports, per decoder, the largest inter-token gap before the long request and while it was in
prefill (from its submit to its first token), plus the long request's TTFT. Only loopback or LAN endpoints."""
import argparse
import ipaddress
import json
import threading
import time
import urllib.parse
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("endpoint")
ap.add_argument("--decoders", type=int, default=3)
ap.add_argument("--long-chars", type=int, default=360_000)
ap.add_argument("--model", default="inkling")
a = ap.parse_args()
host = urllib.parse.urlparse(a.endpoint).hostname
assert host == "localhost" or ipaddress.ip_address(host).is_private or ipaddress.ip_address(host).is_loopback

WORDS = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau".split()


def stream(messages, max_tokens, stamps, done):
    body = {"model": a.model, "messages": messages, "max_tokens": max_tokens, "temperature": 0, "stream": True,
            "reasoning_effort": "none"}
    req = urllib.request.Request(a.endpoint + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if line.startswith("data:") and line != "data: [DONE]":
                ev = json.loads(line[5:])
                if any((c.get("delta") or {}).get("content") for c in ev.get("choices") or []):
                    stamps.append(time.monotonic())
    done.append(time.monotonic())


stamps = [[] for _ in range(a.decoders)]
dones = [[] for _ in range(a.decoders)]
ths = []
for i in range(a.decoders):
    msg = [{"role": "user", "content": f"Count slowly from 1 to 2000, one number per line, request {i}."}]
    th = threading.Thread(target=stream, args=(msg, 1500, stamps[i], dones[i]), daemon=True)
    th.start()
    ths.append(th)
while min(len(s) for s in stamps) < 40:
    time.sleep(0.05)
t_long = time.monotonic()
long_text = " ".join(WORDS[(i * 7) % len(WORDS)] + str(i % 97) for i in range(a.long_chars // 9))
lstamps, ldone = [], []
lt = threading.Thread(target=stream, args=([{"role": "user", "content": long_text + "\nSay OK."}], 8, lstamps, ldone))
lt.start()
lt.join()
t_first = lstamps[0] if lstamps else ldone[0]
for th in ths:
    th.join()


def max_gap(s, lo, hi):
    pts = [x for x in s if lo <= x <= hi]
    return max((b - c for c, b in zip(pts, pts[1:])), default=None)


print(json.dumps({"long_prompt_chars": len(long_text), "long_ttft_s": round(t_first - t_long, 3),
                  "decoders": [{"tokens": len(s), "max_gap_before_s": round(max_gap(s, s[0], t_long) or 0, 3),
                                "max_gap_during_prefill_s": round(max_gap(s, t_long - 1, t_first + 1) or 0, 3)}
                               for s in stamps]}, indent=1))
