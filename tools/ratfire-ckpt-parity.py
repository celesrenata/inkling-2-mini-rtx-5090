#!/usr/bin/env python3
"""Checkpoint parity: run with --phase cold on a fresh engine, then --phase warm on a fresh engine.

cold: send prompt B alone (greedy).  warm: send prompt A, then prompt B, which diverges from A near A's end.
Both write the reply text and token usage to --out; compare the two files with --compare.
Prompts come from local text files only (no production data)."""
import argparse, json, sys, urllib.request

def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.load(r)

def build(path, chars, tail):
    text = open(path, errors="ignore").read()
    while len(text) < chars:
        text += text
    return "Review this code.\n\n" + text[:chars] + "\n\nQUESTION: " + tail

def ask(url, user, max_tokens):
    msgs = user if isinstance(user, list) else [{"role": "user", "content": user}]
    r = post(url + "/v1/chat/completions", {"model": "inkling-2-mini", "messages": msgs,
             "temperature": 0, "max_tokens": max_tokens, "seed": 1})
    return {"text": r["choices"][0]["message"].get("content"), "reasoning": r["choices"][0]["message"].get("reasoning_content"),
            "usage": r["usage"], "finish": r["choices"][0]["finish_reason"]}

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--url", default="http://127.0.0.1:18081")
    a.add_argument("--phase", choices=["cold", "warm"])
    a.add_argument("--src", default="/tmp/ratfire-src.txt")
    a.add_argument("--chars", type=int, default=60000)
    a.add_argument("--max-tokens", type=int, default=96)
    a.add_argument("--out")
    a.add_argument("--mode", choices=["single", "msgs"], default="single")
    a.add_argument("--compare", nargs=2)
    o = a.parse_args()
    if o.compare:
        x, y = (json.load(open(f)) for f in o.compare)
        same = x["text"] == y["text"] and x["reasoning"] == y["reasoning"]
        print("IDENTICAL" if same else "DIFFERENT", x["usage"], y["usage"])
        sys.exit(0 if same else 1)
    pa = build(o.src, o.chars, "Summarise the first function in one sentence.")
    pb = build(o.src, o.chars, "List every global constant, one per line.")
    if o.mode == "msgs":   # an agent turn: the last user message's trailing environment block is rewritten
        head = [{"role": "system", "content": "You are a coding agent."},
                {"role": "user", "content": build(o.src, o.chars // 2, "Read it.")},
                {"role": "assistant", "content": "I have read the file."}]
        env = build(o.src, 6000, "")
        pa = head + [{"role": "user", "content": "Now list the imports.\n<environment_details>time 21:50\n" + env + "</environment_details>"}]
        pb = head + [{"role": "user", "content": "Now list the imports.\n<environment_details>time 21:51\n" + env + "</environment_details>"}]
    res = {}
    if o.phase == "warm":
        res["a"] = ask(o.url, pa, 8)
    res["b"] = ask(o.url, pb, o.max_tokens)
    json.dump(res["b"], open(o.out, "w"))
    print(o.phase, res["b"]["usage"], res["b"]["finish"])
