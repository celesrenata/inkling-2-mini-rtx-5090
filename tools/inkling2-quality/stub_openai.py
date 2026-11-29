"""Stub OpenAI-style server for plumbing checks of `run --endpoint` (no model: replies are fixed, scores are
meaningless). Serves /v1/models, /tokenize (chars/4) and /v1/chat/completions."""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def _send(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._send({"data": [{"id": "stub"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/tokenize":
            n = max(1, len(body.get("prompt", "")) // 4)
            return self._send({"tokens": list(range(n)), "count": n})
        msg = {"role": "assistant", "content": "stub"}
        self._send({"choices": [{"message": msg, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}, "seen_model": body.get("model")})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 18999), H).serve_forever()
