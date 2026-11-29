"""Test doubles: an OpenAI-shaped chat server with pluggable responders, and a fake engine that speaks
READY/GEN/DONE/QUIT and writes score rows. Run `python3 mock.py fake-engine ARGS...` for the engine.
No GPU, no model."""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class MockServer:
    """responder(request_json) -> {"content":..., "tool_calls":[...], "prompt_tokens":n, "finish_reason":...}
    or ("error", status, body_text). Requests are kept in .requests."""

    def __init__(self, responder):
        self.responder = responder
        self.requests: list[dict] = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, obj):
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self._send(200, {"data": [{"id": "mock"}]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                outer.requests.append(body)
                r = outer.responder(body)
                if isinstance(r, tuple) and r[0] == "error":
                    return self._send(r[1], {"error": {"message": r[2]}})
                msg = {"role": "assistant", "content": r.get("content")}
                if r.get("tool_calls"):
                    msg["tool_calls"] = r["tool_calls"]
                pt = r.get("prompt_tokens")
                if pt is None:
                    pt = int(len(json.dumps(body["messages"])) / 3.4)
                extra = {"timings": r["timings"]} if r.get("timings") else {}
                self._send(200, {**extra, "choices": [{"index": 0, "message": msg,
                                              "finish_reason": r.get("finish_reason", "stop")}],
                                 "usage": {"prompt_tokens": pt, "completion_tokens": r.get("completion_tokens", 8),
                                           "total_tokens": pt + 8}})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}"
        self._t = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


def tool_call(name: str, args, call_id: str = "call_0") -> dict:
    return {"id": call_id, "type": "function",
            "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}


# ---------------------------------------------------------------- fake engine
def _row_dist(fmt: str, noise: float, ids: list[int], pos: int, k: int) -> list[tuple[int, float]]:
    """Deterministic top-k (id, logprob) for the context ending at pos. The id set depends only on the prefix;
    `noise` perturbs the logits per format (fmt) so two formats differ by a known amount."""
    seed = int.from_bytes(hashlib.sha256(f"{pos}|{ids[pos]}|{ids[max(0, pos - 1)]}".encode()).digest()[:8], "big")
    r = random.Random(seed)
    cand = r.sample(range(1000), k)
    cand[0] = ids[pos + 1] if r.random() < 0.7 else cand[0]
    if len(set(cand)) < k:
        cand = list(dict.fromkeys(cand))
        cand += [x for x in range(1000, 1000 + k) if x not in cand][: k - len(cand)]
    logits = [r.gauss(0, 2.0) + (3.0 if i == 0 else 0.0) for i in range(k)]
    if noise:
        nr = random.Random(seed ^ int.from_bytes(hashlib.sha256(fmt.encode()).digest()[:8], "big"))
        logits = [x + nr.gauss(0, noise) for x in logits]
    m = max(logits)
    lse = m + math.log(sum(math.exp(x - m) for x in logits))
    lps = [x - lse for x in logits]
    order = sorted(range(k), key=lambda i: (-lps[i], cand[i]))
    return [(cand[i], lps[i]) for i in order]


def fake_engine(argv: list[str], stdin=None, stdout=None) -> int:
    """Speaks the --serve protocol. Flags used: --ppl-out FILE, --kv FMT. Noise per format from env-free table:
    fp8 0.0, nvfp4 0.05 unless `--fake-noise X` is given. Row format: `pos target lp_target lse id:lp ...` where
    pos is the source position (target == ids[pos+1])."""
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    opts = {}
    it = iter(argv)
    for a in it:
        if a in ("--ppl-out", "--kv", "--fake-noise", "--model", "--max-context", "--gpu"):
            opts[a] = next(it, "")
    kv = opts.get("--kv", "fp8")
    noise = float(opts.get("--fake-noise", "0.0" if kv == "fp8" else "0.05"))
    out = opts.get("--ppl-out")
    max_ctx = int(opts.get("--max-context", "0") or 0)
    print("READY", file=stdout, flush=True)
    for line in stdin:
        line = line.strip()
        if line == "QUIT":
            break
        if not line.startswith("GEN "):
            continue
        words = line.split()
        first, top, ids = 0, 8, None
        for w in words[2:]:
            if w.startswith("score_top="):
                top = int(w.split("=")[1])
            elif w.startswith("score="):
                first = int(w.split("=")[1])
            elif "=" not in w:
                ids = [int(x) for x in w.split(",")]
                break
        n = len(ids or [])
        if not ids or first >= n - 2 or (max_ctx and n > max_ctx) or top > 256:
            print("ERR bad request or exceeds capacity", file=stdout, flush=True)
            continue
        k = min(top, 16)
        with open(out, "ab") as f:
            for pos in range(first, n - 1):
                d = _row_dist(kv, noise, ids, pos, k)
                tgt = ids[pos + 1]
                lpt = dict(d).get(tgt, min(lp for _, lp in d) - 1.0)
                f.write((f"{pos} {tgt} {lpt:.6f} 0.000000 " + " ".join(f"{i}:{lp:.6f}" for i, lp in d)
                         + "\n").encode())
        print("DONE", file=stdout, flush=True)
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "fake-engine":
        sys.exit(fake_engine(sys.argv[2:]))
    print("usage: mock.py fake-engine [engine args]", file=sys.stderr)
    sys.exit(2)
