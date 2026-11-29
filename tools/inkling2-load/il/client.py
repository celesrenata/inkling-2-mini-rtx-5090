"""One streaming chat completion with per-chunk timing, usage, error and cancellation capture."""
from __future__ import annotations
import http.client
import json
import socket
import threading
import time
import urllib.parse


def split_endpoint(base):
    u = urllib.parse.urlparse(base if "//" in base else "http://" + base)
    return u.scheme, u.hostname, u.port or (443 if u.scheme == "https" else 80), u.path.rstrip("/")


def _connect(scheme, host, port, timeout):
    cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
    return cls(host, port, timeout=timeout)


def get_text(base, path, timeout=5.0, headers=None):
    scheme, host, port, prefix = split_endpoint(base)
    c = _connect(scheme, host, port, timeout)
    try:
        c.request("GET", prefix + path, headers=headers or {})
        r = c.getresponse()
        return r.status, r.read().decode("utf-8", "replace")
    finally:
        c.close()


def stream_chat(base, body, headers, read_timeout, cancel=None, keep_chunk_ts=True):
    """POST body to <base>/v1/chat/completions with stream=true. Returns (record_fields, reply_text).

    cancel: None or {"phase": "prefill", "after_ms": N} (close the socket N ms after submit, if no token has
    arrived yet) or {"phase": "decode", "after_chunks": K} (close after K token-bearing chunks).
    Times are seconds since submit, taken with time.monotonic().
    """
    scheme, host, port, prefix = split_endpoint(base)
    rec = {"ok": False, "error": None, "http_status": None, "finish_reason": None, "cancel_requested": cancel,
           "cancelled": False, "cancel_phase": None, "queue_s": None, "queue_source": None,
           "first_event_s": None, "first_progress_s": None, "ttft_s": None, "completion_s": None,
           "itl_ms": [], "tpot_ms": None, "chunks": 0, "keepalives": 0, "usage": None,
           "prompt_tokens": None, "completion_tokens": None, "cached_tokens": None, "server_timings": None}
    chunk_ts = []
    text = []
    state = {"closed_by_us": False}
    conn = _connect(scheme, host, port, read_timeout)
    t0 = time.monotonic()
    timer = None

    def kill():
        state["closed_by_us"] = True
        try:
            if conn.sock is not None:
                conn.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            conn.close()
        except OSError:
            pass

    try:
        if cancel and cancel.get("phase") == "prefill":
            timer = threading.Timer(cancel["after_ms"] / 1000.0, kill)
            timer.daemon = True
            timer.start()
        payload = json.dumps(body).encode()
        h = {"Content-Type": "application/json", "Accept": "text/event-stream", **headers}
        conn.request("POST", prefix + "/v1/chat/completions", body=payload, headers=h)
        resp = conn.getresponse()
        rec["http_status"] = resp.status
        if resp.status != 200:
            rec["error"] = f"http_{resp.status}"
            rec["error_body"] = resp.read(300).decode("utf-8", "replace")
            return rec, ""
        last_tok = None
        tok_chunks = 0
        while True:
            line = resp.readline()
            now = time.monotonic()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            if line.startswith(b":"):
                rec["keepalives"] += 1
                continue
            if not line.startswith(b"data:"):
                continue
            data = line[5:].strip()
            if rec["first_event_s"] is None:
                rec["first_event_s"] = now - t0
            if data == b"[DONE]":
                rec["completion_s"] = now - t0
                rec["ok"] = rec["error"] is None
                break
            try:
                obj = json.loads(data)
            except ValueError:
                rec["error"] = "bad_json"
                continue
            if obj.get("prompt_progress") and rec["first_progress_s"] is None:
                rec["first_progress_s"] = now - t0
            if obj.get("prompt_progress"):
                rec["prompt_progress_last"] = obj["prompt_progress"]
                continue
            rec["chunks"] += 1
            if obj.get("error"):
                rec["error"] = "server_error:" + str(obj["error"])[:200]
            if obj.get("usage"):
                rec["usage"] = obj["usage"]
            if obj.get("timings"):
                rec["server_timings"] = obj["timings"]
            for ch in obj.get("choices") or []:
                d = ch.get("delta") or {}
                piece = d.get("content") or d.get("reasoning_content") or d.get("reasoning")
                has_tool = bool(d.get("tool_calls"))
                if piece or has_tool:
                    tok_chunks += 1
                    if rec["ttft_s"] is None:
                        rec["ttft_s"] = now - t0
                    elif last_tok is not None:
                        rec["itl_ms"].append((now - last_tok) * 1000.0)
                    last_tok = now
                    if keep_chunk_ts:
                        chunk_ts.append(round((now - t0) * 1000.0, 2))
                    if d.get("content"):
                        text.append(d["content"])
                    if cancel and cancel.get("phase") == "decode" and tok_chunks >= cancel["after_chunks"]:
                        kill()
                        rec["cancelled"] = True
                        rec["cancel_phase"] = "decode"
                        rec["completion_s"] = now - t0
                        return _finish(rec, chunk_ts, text, t0)
                if ch.get("finish_reason"):
                    rec["finish_reason"] = ch["finish_reason"]
        if state["closed_by_us"]:
            rec["cancelled"] = True
            rec["cancel_phase"] = "decode" if rec["ttft_s"] is not None else "prefill"
            rec["completion_s"] = time.monotonic() - t0
        elif rec["completion_s"] is None and rec["error"] is None:
            rec["error"] = "stream_ended_without_done"
    except (OSError, http.client.HTTPException, ValueError, AttributeError) as e:   # ValueError: a read on a socket we closed
        if state["closed_by_us"]:
            rec["cancelled"] = True
            rec["cancel_phase"] = "decode" if rec["ttft_s"] is not None else "prefill"
            rec["completion_s"] = time.monotonic() - t0
        else:
            rec["error"] = type(e).__name__ + (":timeout" if isinstance(e, socket.timeout) else "")
            rec["error_detail"] = str(e)[:200]
    finally:
        if timer:
            timer.cancel()
        try:
            conn.close()
        except OSError:
            pass
    return _finish(rec, chunk_ts, text, t0)


def _finish(rec, chunk_ts, text, t0):
    if rec["first_progress_s"] is not None:        # the engine said the prompt read began: submit to that is the wait
        rec["queue_s"], rec["queue_source"] = rec["first_progress_s"], "first_prompt_progress"
    elif rec["first_event_s"] is not None:
        rec["queue_s"], rec["queue_source"] = rec["first_event_s"], "first_event"
    u = rec["usage"] or {}
    rec["prompt_tokens"] = u.get("prompt_tokens")
    rec["completion_tokens"] = u.get("completion_tokens")
    rec["cached_tokens"] = (u.get("prompt_tokens_details") or {}).get("cached_tokens")
    if rec["completion_tokens"] is None and rec["ok"]:
        rec["completion_tokens"] = rec["chunks"]       # chunk count: a floor, flagged
        rec["tokens_from_chunks"] = True
    n = rec["completion_tokens"]
    if rec["ok"] and rec["ttft_s"] is not None and rec["completion_s"] is not None and n and n > 1:
        rec["tpot_ms"] = (rec["completion_s"] - rec["ttft_s"]) * 1000.0 / (n - 1)
    if chunk_ts:
        rec["chunk_ts_ms"] = chunk_ts
    return rec, "".join(text)
