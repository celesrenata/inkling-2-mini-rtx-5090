#!/usr/bin/env python3
"""Export sanitized replay records from OmniRoute call_log artifacts (LOCAL ONLY).

  tar c ... | replay_export.py --artifact-tar - --out-dir ~/inkling-workload-private/replay \
        --since 2026-11-22 [--limit N]

Each output record keeps structure and sizes and drops content:
  * message text is replaced by deterministic synthetic words, same estimated token
    length (chars / --chars-per-token); identical source messages map to identical
    synthetic text, so prefix sharing between requests survives
  * tool names are kept; tool schemas become empty object schemas; tool-call
    arguments become {}
  * ids and keys are replaced by keyed hashes; timestamps stay (local file only)
The mapping key lives in the output directory and never leaves it. The directory
must be mode 0700 and outside any git work tree. Even sanitized, these files are
not to be committed: structure plus timing can still characterize the user.
Only counts are printed.
"""
import argparse, hashlib, hmac, json, math, os, secrets, stat, subprocess, sys, tarfile

WORDS = ("the of and to in is that for it as was with be by on not he this are or his from at "
         "which but have an had they you were their one all we can her has there been if more "
         "when will would who so no out up said what about than into them could other time "
         "some these two may then do first any like my now over such our man me even most made "
         "after also did many before must through back years where much your way well down "
         "should because each just those people how too little state good very make world "
         "still own see men work long get here between both life being under never day same "
         "another know while last might us great old year off come since against go came right "
         "used take three").split()
STUB_SCHEMA = {"type": "object", "properties": {}, "additionalProperties": True}


def check_out_dir(d):
    os.makedirs(d, mode=0o700, exist_ok=True)
    if stat.S_IMODE(os.stat(d).st_mode) != 0o700:
        raise SystemExit("out dir must be mode 0700: %s" % d)
    r = subprocess.run(["git", "-C", d, "rev-parse", "--is-inside-work-tree"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        raise SystemExit("out dir is inside a git work tree; refusing: %s" % d)


def load_key(d):
    p = os.path.join(d, ".key")
    if not os.path.exists(p):
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    return open(p).read().strip().encode()


def synth(key, content, tokens):
    """Deterministic words; tokens approximates the target token count (1 word ~ 1 token)."""
    seed = hmac.new(key, content.encode("utf-8", "replace"), hashlib.sha256).digest()
    out, i, block = [], 0, seed
    while len(out) < tokens:
        if i + 2 > len(block):
            block, i = hashlib.sha256(block).digest(), 0
        out.append(WORDS[int.from_bytes(block[i:i + 2], "big") % len(WORDS)])
        i += 2
    return " ".join(out)


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict)
                       and isinstance(p.get("text"), str))
    return ""


def sanitize(j, key, cpt, t0):
    body = j.get("requestBody")
    if not isinstance(body, dict) or not isinstance(body.get("messages"), list):
        return None
    sm = j.get("summary") or {}
    tk = sm.get("tokens") or {}

    def st(txt):
        return synth(key, txt, max(1, math.ceil(len(txt) / cpt))) if txt else ""

    msgs = []
    for m in body["messages"]:
        if not isinstance(m, dict):
            continue
        o = {"role": m.get("role")}
        txt = text_of(m.get("content"))
        o["content"] = st(txt)
        if isinstance(m.get("tool_calls"), list):
            o["tool_calls"] = [{"name": (tc.get("function") or {}).get("name"), "arguments": "{}"}
                               for tc in m["tool_calls"] if isinstance(tc, dict)]
        if m.get("role") == "tool":
            o["tool_call_ref"] = "stub"
        msgs.append(o)
    tools = [{"type": "function", "function": {"name": (t.get("function") or {}).get("name"),
                                               "description": "", "parameters": STUB_SCHEMA}}
             for t in body.get("tools") or [] if isinstance(t, dict) and (t.get("function") or {}).get("name")]
    rf = body.get("response_format")
    params = {"stream": bool(body.get("stream")),
              "max_tokens": body.get("max_completion_tokens") or body.get("max_tokens"),
              "tool_choice": body.get("tool_choice") if isinstance(body.get("tool_choice"), str) else None,
              "response_format": {"type": rf.get("type")} if isinstance(rf, dict) else None}
    ts = sm.get("timestamp")
    return {"id": hmac.new(key, str(sm.get("id")).encode(), hashlib.sha256).hexdigest()[:12],
            "ts": ts, "messages": msgs, "tools": tools, "params": params,
            "recorded": {"input_tokens": tk.get("in"), "output_tokens": tk.get("out"), "cache_read": tk.get("cacheRead"),
                         "duration_ms": sm.get("duration"), "status": sm.get("status")}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-tar", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--since", default="0000-00-00")
    ap.add_argument("--until", default="9999-99-99", help="last day folder included (YYYY-MM-DD)")
    ap.add_argument("--model-regex", default="qwen")
    ap.add_argument("--chars-per-token", type=float, default=3.5)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    check_out_dir(a.out_dir)
    key = load_key(a.out_dir)
    import re
    pat = re.compile(a.model_regex, re.I)
    fo = sys.stdin.buffer if a.artifact_tar == "-" else open(a.artifact_tar, "rb")
    recs = []
    with tarfile.open(fileobj=fo, mode="r|*") as tf:
        for m in tf:
            if not m.isfile() or not m.name.endswith(".json"):
                continue
            day = m.name.lstrip("./").split("/")[0]
            if day < a.since[:10] or day > a.until[:10]:
                continue
            try:
                j = json.loads(tf.extractfile(m).read())
            except ValueError:
                continue
            if not pat.search(str((j.get("summary") or {}).get("model") or "")):
                continue
            r = sanitize(j, key, a.chars_per_token, None)
            if r:
                recs.append(r)
                if a.limit and len(recs) >= a.limit:
                    break
    recs.sort(key=lambda r: r["ts"] or "")
    p = os.path.join(a.out_dir, "replay.jsonl")
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    print(json.dumps({"records": len(recs), "file_mode": "0600", "out_dir_mode": "0700"}))


if __name__ == "__main__":
    main()
