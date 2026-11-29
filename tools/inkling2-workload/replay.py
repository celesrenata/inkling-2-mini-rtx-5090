#!/usr/bin/env python3
"""Replay sanitized OmniRoute request shapes (replay_export.py output) against a LAN test endpoint (WS-F-2).

  replay.py --replay ~/inkling-workload-private/replay-1125/replay.jsonl --endpoint http://127.0.0.1:18090 \
            --model inkling --window-minutes 60 [--window-start ISO | busiest] [--speed 1] [--max-tokens-cap 512] \
            --out DIR

Open loop: each request is sent at its recorded offset in the window (divided by --speed); the history is the
recorded one (synthetic text, stub tool results), never built from the model's reply, and no tool is executed.
The endpoint must be loopback or a private LAN address. Writes DIR/requests.jsonl (sizes, timings, usage; no text)
and DIR/summary.json. Reuse is compared on the same requests with what Qwen recorded (cacheRead / input tokens).
"""
import argparse, datetime as dt, ipaddress, json, os, statistics, sys, threading, time, urllib.parse, urllib.request


def lan_only(url):
    host = urllib.parse.urlparse(url).hostname or ""
    if host == "localhost":
        return
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        raise SystemExit(f"endpoint host must be an IP or localhost: {host}")
    if not (ip.is_loopback or ip.is_private):
        raise SystemExit(f"refusing non-LAN endpoint {host}")


def ts(r):
    return dt.datetime.fromisoformat(r["ts"].replace("Z", "+00:00")).timestamp()


def to_openai(msgs):
    """Recorded messages -> valid chat messages: assistant tool calls get ids, tool messages answer them in order."""
    out, pending, n = [], [], 0
    for m in msgs:
        o = {"role": m["role"], "content": m.get("content") or ""}
        if m.get("tool_calls"):
            calls = []
            for tc in m["tool_calls"]:
                n += 1
                calls.append({"id": f"call_{n}", "type": "function", "function": {"name": tc.get("name") or "tool", "arguments": "{}"}})
            o["tool_calls"], pending = calls, [c["id"] for c in calls]
        if m["role"] == "tool":
            o["tool_call_id"] = pending.pop(0) if pending else f"call_{n}"
        out.append(o)
    return out


def pick_window(recs, minutes, start):
    t = sorted(ts(r) for r in recs)
    if start != "busiest":
        t0 = dt.datetime.fromisoformat(start.replace("Z", "+00:00")).timestamp()
    else:  # the window with the most requests
        w, best, j = minutes * 60, (0, t[0]), 0
        for i in range(len(t)):
            while t[i] - t[j] > w:
                j += 1
            if i - j + 1 > best[0]:
                best = (i - j + 1, t[j])
        t0 = best[1]
    return [r for r in recs if t0 <= ts(r) < t0 + minutes * 60], t0


def send(endpoint, model, r, cap, out, lock, t_base, extra):
    p = r["params"]
    body = {"model": model, "messages": to_openai(r["messages"]), "stream": True, "stream_options": {"include_usage": True},
            "max_tokens": min(cap, p.get("max_tokens") or cap), "temperature": 0}
    if r["tools"]:
        body["tools"] = r["tools"]
        if p.get("tool_choice"):
            body["tool_choice"] = p["tool_choice"]
    body.update(extra)
    rec = {"id": r["id"], "t_submit": time.monotonic() - t_base, "recorded": r["recorded"], "n_messages": len(r["messages"]),
           "ok": False, "ttft_s": None, "e2e_s": None, "usage": None, "finish_reason": None, "error": None, "tool_calls": 0}
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(endpoint + "/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:") or line == "data: [DONE]":
                    continue
                ev = json.loads(line[5:])
                if ev.get("usage"):
                    rec["usage"] = ev["usage"]
                for ch in ev.get("choices") or []:
                    d = ch.get("delta") or {}
                    if rec["ttft_s"] is None and (d.get("content") or d.get("reasoning_content") or d.get("tool_calls")):
                        rec["ttft_s"] = time.monotonic() - t0
                    if d.get("tool_calls"):
                        rec["tool_calls"] = max(rec["tool_calls"], max(tc.get("index", 0) for tc in d["tool_calls"]) + 1)
                    if ch.get("finish_reason"):
                        rec["finish_reason"] = ch["finish_reason"]
        rec["ok"] = True
    except urllib.error.HTTPError as e:
        rec["error"] = f"http_{e.code}: {e.read()[:300].decode('utf-8', 'replace')}"
    except Exception as e:  # noqa: BLE001 - recorded, not raised
        rec["error"] = f"{type(e).__name__}: {e}"[:300]
    rec["e2e_s"] = time.monotonic() - t0
    with lock:
        out.write(json.dumps(rec) + "\n")
        out.flush()


def q(xs, p):
    xs = sorted(x for x in xs if x is not None)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


def summarize(rows, window_t0, args):
    ok = [r for r in rows if r["ok"] and r["usage"]]
    pt = sum(r["usage"].get("prompt_tokens") or 0 for r in ok)
    ct = sum((r["usage"].get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for r in ok)
    rin = sum(r["recorded"].get("input_tokens") or 0 for r in ok)
    rcr = sum(r["recorded"].get("cache_read") or 0 for r in ok)
    bins = {}
    for r in ok:
        k = min(4, (r["usage"].get("prompt_tokens") or 0) // 32768)
        bins.setdefault(f"{32 * k}K+", []).append(r)
    errs = {}
    for r in rows:
        if not r["ok"]:
            errs[(r["error"] or "?").split(":")[0]] = errs.get((r["error"] or "?").split(":")[0], 0) + 1
    return {"window_start_utc": dt.datetime.fromtimestamp(window_t0, dt.timezone.utc).isoformat(), "window_minutes": args.window_minutes,
            "speed": args.speed, "max_tokens_cap": args.max_tokens_cap, "requests": len(rows), "ok": len(ok), "errors": errs,
            "prompt_tokens": pt, "cached_tokens": ct, "reuse": ct / pt if pt else None,
            "recorded_qwen": {"input_tokens": rin, "cache_read": rcr, "reuse": rcr / rin if rin else None},
            "finish": {k: sum(1 for r in ok if r["finish_reason"] == k) for k in {r["finish_reason"] for r in ok}},
            "ttft_s": {"p50": q([r["ttft_s"] for r in ok], .5), "p95": q([r["ttft_s"] for r in ok], .95)},
            "e2e_s": {"p50": q([r["e2e_s"] for r in ok], .5), "p95": q([r["e2e_s"] for r in ok], .95)},
            "by_prompt_size": {k: {"n": len(v), "ttft_p50": q([r["ttft_s"] for r in v], .5), "ttft_p95": q([r["ttft_s"] for r in v], .95),
                                   "reuse": (sum((r["usage"].get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for r in v)
                                             / max(1, sum(r["usage"].get("prompt_tokens") or 0 for r in v)))}
                               for k, v in sorted(bins.items())},
            "completion_tokens": sum(r["usage"].get("completion_tokens") or 0 for r in ok),
            "requests_with_tool_calls": sum(1 for r in ok if r["tool_calls"])}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--replay", required=True)
    ap.add_argument("--endpoint", required=True)
    ap.add_argument("--model", default="inkling")
    ap.add_argument("--window-minutes", type=float, default=60)
    ap.add_argument("--window-start", default="busiest")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--max-tokens-cap", type=int, default=512)
    ap.add_argument("--max-input-tokens", type=int, default=0, help="skip requests whose recorded input exceeds this")
    ap.add_argument("--extra-body", default="{}")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    lan_only(a.endpoint)
    recs = [json.loads(l) for l in open(a.replay)]
    win, t0 = pick_window(recs, a.window_minutes, a.window_start)
    skipped = [r for r in win if a.max_input_tokens and (r["recorded"].get("input_tokens") or 0) > a.max_input_tokens]
    win = [r for r in win if r not in skipped]
    os.makedirs(a.out, exist_ok=True)
    plan = {"window_start_utc": dt.datetime.fromtimestamp(t0, dt.timezone.utc).isoformat(), "requests": len(win),
            "skipped_over_max_input": len(skipped), "recorded_input_tokens": sum(r["recorded"].get("input_tokens") or 0 for r in win)}
    print(json.dumps(plan))
    if a.dry_run:
        return 0
    extra, lock, threads = json.loads(a.extra_body), threading.Lock(), []
    t_base = time.monotonic()
    with open(os.path.join(a.out, "requests.jsonl"), "w") as out:
        for r in sorted(win, key=ts):
            delay = (ts(r) - t0) / a.speed - (time.monotonic() - t_base)
            if delay > 0:
                time.sleep(delay)
            th = threading.Thread(target=send, args=(a.endpoint, a.model, r, a.max_tokens_cap, out, lock, t_base, extra), daemon=True)
            th.start()
            threads.append(th)
        for th in threads:
            th.join()
    rows = [json.loads(l) for l in open(os.path.join(a.out, "requests.jsonl"))]
    s = summarize(rows, t0, a)
    s["skipped_over_max_input"] = len(skipped)
    json.dump(s, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    print(json.dumps(s, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
