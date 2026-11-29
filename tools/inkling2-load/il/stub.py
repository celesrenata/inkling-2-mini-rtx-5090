"""Stub OpenAI-style streaming server for the selftest and for plumbing checks (no model: the text is filler).

Models just enough serving behaviour to exercise the load tool: a slot limit with a FIFO wait, prefill time per
uncached prompt token (serialised like Basalt's single engine thread, optional), per-token decode time, a per-session
prefix cache, SSE keep-alives, the final usage chunk, Prometheus /metrics and client-disconnect detection. The timings
are parameters of the stub, not measurements of anything.
"""
from __future__ import annotations
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_SECRET = re.compile(r"AGENT-SECRET-[0-9a-f]{12}")


class StubState:
    def __init__(self, slots=4, prefill_ms_per_tok=0.002, tok_ms=2.0, reply_tokens=12, serial_prefill=True,
                 leak_every=0, error_every=0):
        self.slots = threading.Semaphore(slots)
        self.n_slots = slots
        self.prefill_lock = threading.Lock() if serial_prefill else None
        self.prefill_ms_per_tok, self.tok_ms, self.reply_tokens = prefill_ms_per_tok, tok_ms, reply_tokens
        self.leak_every, self.error_every = leak_every, error_every
        self.lock = threading.Lock()
        self.running = self.waiting = 0
        self.requests = self.cancelled = self.prompt_tokens = self.gen_tokens = self.cached_tokens = 0
        self.ttft_sum = 0.0
        self.ttft_n = 0
        self.session_prompt = {}
        self.seen_secrets = []
        self.max_running = 0
        self.sessions_seen = set()

    def metrics_text(self):
        with self.lock:
            rows = [("basalt_requests_running", self.running), ("basalt_requests_waiting", self.waiting),
                    ("basalt_prompt_tokens_total", self.prompt_tokens), ("basalt_generation_tokens_total", self.gen_tokens),
                    ("basalt_prefix_cache_hit_tokens_total", self.cached_tokens),
                    ("basalt_prefix_cache_query_tokens_total", self.prompt_tokens),
                    ("basalt_draft_tokens_total", self.gen_tokens * 2), ("basalt_draft_tokens_accepted_total", self.gen_tokens),
                    ("basalt_time_to_first_token_seconds_sum", self.ttft_sum), ("basalt_time_to_first_token_seconds_count", self.ttft_n),
                    ("basalt_gpu_power_watts", 100.0 + 10.0 * self.running)]
        out = []
        for n, v in rows:
            out += [f"# TYPE {n} gauge", f'{n}{{model_name="stub"}} {v}']
        return "\n".join(out) + "\n"


def make_handler(st):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _json(self, code, obj):
            b = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/metrics":
                b = st.metrics_text().encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; version=0.0.4")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            else:
                self._json(200, {"data": [{"id": "stub"}]})

        def _sse(self, obj):
            self.wfile.write(b"data: " + (obj if isinstance(obj, bytes) else json.dumps(obj).encode()) + b"\n\n")
            self.wfile.flush()

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            msgs = body.get("messages") or []
            text = "".join(m.get("content") or "" for m in msgs)
            ptoks = max(1, len(text) // 4)
            sess = self.headers.get("x-session-id")
            with st.lock:
                st.requests += 1
                nreq = st.requests
                st.waiting += 1
            if st.error_every and nreq % st.error_every == 0:
                with st.lock:
                    st.waiting -= 1
                return self._json(503, {"error": "stub overload"})
            t_in = time.monotonic()
            try:
                # like Basalt's OpenAI handler: the answer starts with a role chunk before the request has a slot
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                self._write_chunked(b"data: " + json.dumps({"choices": [{"delta": {"role": "assistant", "content": ""}}]}).encode() + b"\n\n")
            except OSError:
                with st.lock:
                    st.waiting -= 1
                    st.cancelled += 1
                self.close_connection = True
                return
            st.slots.acquire()
            try:
                with st.lock:
                    st.waiting -= 1
                    st.running += 1
                    st.max_running = max(st.max_running, st.running)
                if body.get("return_progress"):
                    self._write_chunked(b"data: " + json.dumps({"choices": [{"delta": {"role": "assistant", "content": None}}],
                                                                "prompt_progress": {"total": ptoks, "processed": 0}}).encode() + b"\n\n")
                cached = 0
                prev = st.session_prompt.get(sess) if sess else None
                if prev:
                    n = 0
                    for a, b in zip(prev, text):
                        if a != b:
                            break
                        n += 1
                    cached = n // 4
                if sess:
                    st.session_prompt[sess] = text
                new = max(ptoks - cached, 1)
                if st.prefill_lock:
                    with st.prefill_lock:
                        time.sleep(new * st.prefill_ms_per_tok / 1000.0)
                else:
                    time.sleep(new * st.prefill_ms_per_tok / 1000.0)
                n_out = min(int(body.get("max_tokens") or 64), st.reply_tokens)
                secrets = _SECRET.findall(msgs[0].get("content") or "") if msgs else []
                mine = secrets[0] if secrets else None
                tail = []
                if mine and "`CODE: " in (msgs[-1].get("content") or ""):
                    tail = ["\nCODE: " + mine]
                    with st.lock:
                        st.seen_secrets.append(mine)
                        if st.leak_every and nreq % st.leak_every == 0:
                            others = [s for s in st.seen_secrets if s != mine]
                            if others:
                                tail = ["\nCODE: " + others[0]] + tail     # a contaminated reply, for the detector's test
                pieces = [f"w{i} " for i in range(n_out)] + tail
                first = True
                for i, piece in enumerate(pieces):
                    time.sleep(st.tok_ms / 1000.0)
                    if i % 4 == 3:
                        self._write_chunked(b": keep-alive\n\n")
                    self._write_chunked(b"data: " + json.dumps({"choices": [{"delta": {"content": piece}}]}).encode() + b"\n\n")
                    if first:
                        with st.lock:
                            st.ttft_sum += time.monotonic() - t_in
                            st.ttft_n += 1
                        first = False
                    with st.lock:
                        st.gen_tokens += 1
                final = {"choices": [{"delta": {}, "finish_reason": "stop"}],
                         "usage": {"prompt_tokens": ptoks, "completion_tokens": len(pieces), "total_tokens": ptoks + len(pieces),
                                   "prompt_tokens_details": {"cached_tokens": cached}}}
                self._write_chunked(b"data: " + json.dumps(final).encode() + b"\n\n")
                self._write_chunked(b"data: [DONE]\n\n")
                self.wfile.write(b"0\r\n\r\n")
                self.wfile.flush()
                with st.lock:
                    st.prompt_tokens += ptoks
                    st.cached_tokens += cached
            except (BrokenPipeError, ConnectionResetError, OSError):
                with st.lock:
                    st.cancelled += 1
                self.close_connection = True
            finally:
                st.slots.release()
                with st.lock:
                    st.running -= 1

        def _write_chunked(self, payload):
            self.wfile.write(b"%x\r\n" % len(payload) + payload + b"\r\n")
            self.wfile.flush()
    return H


class _Quiet(ThreadingHTTPServer):
    def handle_error(self, request, client_address):   # a client that resets its connection is not news
        pass


class _Quiet(ThreadingHTTPServer):
    def handle_error(self, request, client_address):   # a client that resets its connection is not news
        pass


class StubServer:
    def __init__(self, **kw):
        self.state = StubState(**kw)
        self.httpd = _Quiet(("127.0.0.1", 0), make_handler(self.state))
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def start(self):
        self.thread.start()
        return f"http://127.0.0.1:{self.port}"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
