"""HTTP path: start `serve.server` from the Basalt tree, and an OpenAI-style chat client."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request

REFUSAL_WORDS = ("context", "capacity", "too long", "too many tokens", "exceeds", "kv", "max_context", "no room")


class ServerError(Exception):
    pass


class ChatClient:
    def __init__(self, base_url: str, timeout: float = 1800.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def chat(self, messages, *, seed: int, max_tokens: int, effort: str | None = None, tools=None,
             temperature: float | None = 0, model: str | None = None) -> dict:
        """One chat completion. Returns {ok, capacity_refused, content, tool_calls, finish_reason, prompt_tokens,
        completion_tokens, seconds, error, usage, timings}. Never raises for HTTP errors. temperature=None omits the
        field (the server's own default applies); effort=None omits reasoning_effort."""
        body = {"messages": messages, "seed": seed, "max_tokens": max_tokens}
        if temperature is not None:
            body["temperature"] = temperature
        if model:
            body["model"] = model
        if effort:
            body["reasoning_effort"] = effort
        if tools:
            body["tools"] = tools
        req = urllib.request.Request(self.base_url + "/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        t0 = time.time()
        out = {"ok": False, "capacity_refused": False, "content": None, "tool_calls": None, "finish_reason": None,
               "prompt_tokens": None, "completion_tokens": None, "seconds": 0.0, "error": None, "usage": None,
               "timings": None}
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            out["error"] = f"HTTP {e.code}: {text[:500]}"
            out["capacity_refused"] = e.code in (400, 413, 422, 503) and any(w in text.lower() for w in REFUSAL_WORDS)
            out["seconds"] = time.time() - t0
            return out
        except (urllib.error.URLError, OSError, ValueError) as e:
            out["error"] = repr(e)
            out["seconds"] = time.time() - t0
            return out
        out["seconds"] = time.time() - t0
        try:
            ch = data["choices"][0]
            msg = ch["message"]
            out.update(ok=True, content=msg.get("content"), tool_calls=msg.get("tool_calls"),
                       finish_reason=ch.get("finish_reason"),
                       reasoning=msg.get("reasoning_content") or msg.get("reasoning"))
            u = data.get("usage") or {}
            out["usage"] = data.get("usage")
            out["timings"] = data.get("timings")
            out["prompt_tokens"] = u.get("prompt_tokens")
            out["completion_tokens"] = u.get("completion_tokens")
        except (KeyError, IndexError, TypeError) as e:
            out["error"] = f"unexpected response shape: {e!r}"
        return out

    def wait_ready(self, timeout: float = 600.0, proc: subprocess.Popen | None = None) -> None:
        """Ready = the port answers HTTP (any status) on /v1/models."""
        end = time.time() + timeout
        while time.time() < end:
            if proc is not None and proc.poll() is not None:
                raise ServerError(f"server exited with code {proc.returncode} before it was ready")
            try:
                urllib.request.urlopen(self.base_url + "/v1/models", timeout=5).read()
                return
            except urllib.error.HTTPError:
                return
            except (urllib.error.URLError, OSError, socket.timeout):
                time.sleep(1.0)
        raise ServerError(f"server not ready after {timeout:.0f}s")


def server_command(py: str, engine_bin: str, model: str, port: int, max_context: int, kv: str,
                   engine_args: list[str]) -> list[str]:
    return [py, "-m", "serve.server", "--engine-bin", engine_bin, "--model", model, "--port", str(port),
            "--max-context", str(max_context), "--kv", kv, *engine_args]


def basalt_root_of(engine_bin: str) -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(engine_bin)))


class ServerProcess:
    """`PY -m serve.server ...` with cwd = BASALT_ROOT (dirname(dirname(BIN))) unless given."""

    def __init__(self, *, py: str, engine_bin: str, model: str, port: int, max_context: int, kv: str,
                 engine_args: list[str] | None = None, basalt_root: str | None = None, log_path: str | None = None):
        self.cmd = server_command(py, engine_bin, model, port, max_context, kv, engine_args or [])
        self.cwd = basalt_root or basalt_root_of(engine_bin)
        self.log_path = log_path
        self.port = port
        self.proc: subprocess.Popen | None = None
        self.client = ChatClient(f"http://127.0.0.1:{port}")

    def start(self, timeout: float = 600.0) -> ChatClient:
        log = open(self.log_path, "ab") if self.log_path else subprocess.DEVNULL
        self._log = log
        self.proc = subprocess.Popen(self.cmd, cwd=self.cwd, stdout=log, stderr=subprocess.STDOUT)
        try:
            self.client.wait_ready(timeout, self.proc)
        except ServerError:
            self.stop()
            raise
        return self.client

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if getattr(self, "_log", subprocess.DEVNULL) is not subprocess.DEVNULL:
            self._log.close()

    def __enter__(self):
        self.start()
        return self.client

    def __exit__(self, *exc):
        self.stop()
