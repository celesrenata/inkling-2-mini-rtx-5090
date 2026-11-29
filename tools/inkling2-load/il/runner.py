"""Runs one matrix cell: N closed-loop agent threads against one endpoint, raw JSONL plus a summary."""
from __future__ import annotations
import json
import os
import random
import threading
import time

from . import client, scenarios, scrape, stats


class CellConfig:
    def __init__(self, **kw):
        self.name = kw["name"]
        self.agents = kw["agents"]
        self.ctx = kw["ctx"]
        self.mix = kw.get("mix", "hetero")
        self.base = kw["base"]
        self.model = kw.get("model", "default")
        self.turns = kw.get("turns", 3)
        self.duration = kw.get("duration", 0.0)
        self.think_ms = kw.get("think_ms", 0.0)
        self.stagger_ms = kw.get("stagger_ms", 0.0)
        self.cpt = kw.get("chars_per_token", 4.0)
        self.seed = kw.get("seed", 1)
        self.max_tokens = kw.get("max_tokens")           # override for every kind
        self.fill = kw.get("fill")                       # override for every kind
        self.fill_scale = kw.get("fill_scale", 1.0)
        self.temperature = kw.get("temperature", 0.0)
        self.canary = kw.get("canary", False)
        self.cancel_frac = kw.get("cancel_frac", 0.0)
        self.cancel_phase = kw.get("cancel_phase", "mixed")   # prefill | decode | mixed
        self.cancel_prefill_ms = kw.get("cancel_prefill_ms", 500)
        self.cancel_decode_chunks = kw.get("cancel_decode_chunks", 16)
        self.shared_prefix_chars = kw.get("shared_prefix_chars", 0)
        self.session_header = kw.get("session_header", "x-session-id")
        self.api_key = kw.get("api_key")
        self.read_timeout = kw.get("read_timeout", 3600.0)
        self.metrics_interval = kw.get("metrics_interval", 1.0)
        self.scrape_metrics = kw.get("scrape_metrics", True)
        self.gpu = kw.get("gpu", "auto")                 # auto | off | local | ssh:HOST
        self.gpu_interval = kw.get("gpu_interval", 2.0)
        self.gpu_index = kw.get("gpu_index")
        self.keep_chunk_ts = kw.get("keep_chunk_ts", True)
        self.extra_body = kw.get("extra_body") or {}
        self.return_progress = kw.get("return_progress", False)
        self.keep_text = kw.get("keep_text", False)

    def as_dict(self):
        return {k: v for k, v in self.__dict__.items() if k != "api_key"}


class Agent(threading.Thread):
    def __init__(self, idx, kind, cfg, run_id, t_zero, out, out_lock, deadline, leaks):
        super().__init__(daemon=True, name=f"agent-{idx}")
        self.idx, self.kind, self.cfg, self.run_id = idx, kind, cfg, run_id
        self.t_zero, self.out, self.out_lock, self.deadline = t_zero, out, out_lock, deadline
        fill = cfg.fill if cfg.fill is not None else None
        if fill is None:
            fill = scenarios.KIND_DEFAULTS[kind]["fill"] * cfg.fill_scale
        self.wl = scenarios.Workload(kind, idx, run_id, cfg.ctx, cfg.cpt, cfg.seed, fill=fill,
                                     max_tokens=cfg.max_tokens, canary=cfg.canary,
                                     shared_prefix_chars=cfg.shared_prefix_chars)
        self.rng = random.Random(f"{cfg.seed}/{run_id}/cancel/{idx}")
        self.records = []
        self.leaks = leaks
        self.first_submit = None
        self.last_end = None

    def _cancel_plan(self):
        c = self.cfg
        if c.cancel_frac <= 0 or self.rng.random() >= c.cancel_frac:
            return None
        phase = c.cancel_phase if c.cancel_phase != "mixed" else self.rng.choice(("prefill", "decode"))
        if phase == "prefill":
            return {"phase": "prefill", "after_ms": c.cancel_prefill_ms}
        return {"phase": "decode", "after_chunks": c.cancel_decode_chunks}

    def run(self):
        c = self.cfg
        time.sleep(self.idx * c.stagger_ms / 1000.0)
        reply = None
        turn = 0
        while True:
            if c.turns and turn >= c.turns:
                break
            if c.duration and time.monotonic() >= self.deadline:
                break
            turn += 1
            msgs = self.wl.next_messages(reply)
            body = {"model": c.model, "messages": msgs, "stream": True, "max_tokens": self.wl.max_tokens,
                    "temperature": c.temperature, "stream_options": {"include_usage": True}}
            if c.return_progress:
                body["return_progress"] = True     # llama.cpp's field, which Basalt's OpenAI API answers with prompt_progress
            body.update(c.extra_body)
            headers = {}
            if c.session_header:
                headers[c.session_header] = f"{self.run_id}-agent-{self.idx}"
            if c.api_key:
                headers["Authorization"] = "Bearer " + c.api_key
            cancel = self._cancel_plan()
            t_submit = time.monotonic()
            rec, text = client.stream_chat(c.base, body, headers, c.read_timeout, cancel, c.keep_chunk_ts)
            t_end = time.monotonic()
            if self.first_submit is None:
                self.first_submit = t_submit
            self.last_end = t_end
            rec.update({"run": self.run_id, "cell": c.name, "agent": self.idx, "kind": self.kind, "turn": turn,
                        "epoch": self.wl.epoch, "t_submit_s": round(t_submit - self.t_zero, 4),
                        "t_end_s": round(t_end - self.t_zero, 4), "ctx": c.ctx, "max_tokens": self.wl.max_tokens,
                        "est_prompt_tokens": self.wl.est_prompt_tokens(msgs)})
            if c.keep_text:
                rec["text"] = text      # the reply as streamed (content only), for token-equality checks between runs
            if c.canary and rec["ok"]:
                rec["canary_ok"], rec["foreign_secrets"] = self._check_canary(text)
            self.records.append(rec)
            with self.out_lock:
                self.out.write(json.dumps(rec) + "\n")
                self.out.flush()
            reply = text if rec["ok"] else None
            if c.think_ms:
                time.sleep(c.think_ms / 1000.0)

    def _check_canary(self, text):
        foreign = sorted({s for s in _SECRET_RE.findall(text) if s != self.wl.secret})
        return (f"CODE: {self.wl.secret}" in text), foreign


import re
_SECRET_RE = re.compile(r"AGENT-SECRET-[0-9a-f]{12}")


def calibrate(base, model, headers, cpt_default=4.0):
    """Measure chars per token through the endpoint: two probes of different size, max_tokens 1."""
    pts = []
    for chars in (2000, 8000):
        text = scenarios.code_text(random.Random(chars), chars)
        body = {"model": model, "messages": [{"role": "user", "content": text}], "stream": True, "max_tokens": 1,
                "temperature": 0, "stream_options": {"include_usage": True}}
        rec, _ = client.stream_chat(base, body, headers, 600.0)
        if not rec.get("prompt_tokens"):
            return cpt_default, {"error": rec.get("error") or "no usage in the stream"}
        pts.append((len(text), rec["prompt_tokens"]))
    (c1, t1), (c2, t2) = pts
    if t2 <= t1:
        return cpt_default, {"error": "probe token counts did not grow", "points": pts}
    return (c2 - c1) / (t2 - t1), {"points": pts}


def run_cell(cfg, out_dir, run_id):
    os.makedirs(out_dir, exist_ok=True)
    kinds = scenarios.assign_kinds(cfg.mix, cfg.agents)
    t_zero = time.monotonic()
    wall0 = time.time()
    deadline = t_zero + cfg.duration if cfg.duration else float("inf")
    headers = {"Authorization": "Bearer " + cfg.api_key} if cfg.api_key else {}
    samplers = []
    metrics_path, gpu_path = os.path.join(out_dir, "metrics.jsonl"), os.path.join(out_dir, "gpu.jsonl")
    notes = []
    if cfg.scrape_metrics:
        try:
            st, _ = client.get_text(cfg.base, "/metrics", 5.0, headers)
        except OSError as e:
            st = None
            notes.append(f"/metrics unreachable ({type(e).__name__}): no server metrics for this cell")
        if st == 200:
            s = scrape.Sampler("metrics", cfg.metrics_interval, scrape.metrics_fn(cfg.base, headers), metrics_path, t_zero)
            samplers.append(s)
        elif st is not None:
            notes.append(f"/metrics returned HTTP {st}: no server metrics for this cell")
    gpu_mode = "off"
    if cfg.gpu != "off":
        ssh = cfg.gpu[4:] if cfg.gpu.startswith("ssh:") else None
        if cfg.gpu in ("auto", "local") or ssh:
            if scrape.gpu_available(ssh):
                gpu_mode = "ssh:" + ssh if ssh else "local"
                samplers.append(scrape.Sampler("gpu", cfg.gpu_interval, scrape.gpu_fn(ssh, cfg.gpu_index), gpu_path, t_zero))
            else:
                notes.append("nvidia-smi " + ("(ssh) " if ssh else "") + "not available on this machine: no GPU power/memory samples")
    for s in samplers:
        s.start()
    out_lock = threading.Lock()
    agents = []
    with open(os.path.join(out_dir, "requests.jsonl"), "w") as out:
        for i, k in enumerate(kinds):
            agents.append(Agent(i, k, cfg, run_id, t_zero, out, out_lock, deadline, None))
        t_start = time.monotonic()
        for a in agents:
            a.start()
        for a in agents:
            a.join()
        t_stop = time.monotonic()
    for s in samplers:
        s.stop()
    for s in samplers:
        if s.last_error:
            notes.append(f"{s.name} sampler error (last): {s.last_error}")
    records = [r for a in agents for r in a.records]
    firsts = [a.first_submit for a in agents if a.first_submit is not None]
    ends = [a.last_end for a in agents if a.last_end is not None]
    wall = (max(ends) - min(firsts)) if firsts and ends else (t_stop - t_start)
    summ = stats.summarize(records, wall, cfg.agents)
    summ["cell"] = {"name": cfg.name, "agents": cfg.agents, "ctx_per_agent": cfg.ctx,
                    "total_ctx_positions": cfg.agents * cfg.ctx, "mix": cfg.mix, "kinds": kinds,
                    "started_unix": wall0}
    prompt_tok = [(r.get("prompt_tokens"), r.get("est_prompt_tokens")) for r in records if r.get("ok") and r.get("prompt_tokens")]
    summ["prompt_size"] = {"mean_actual_tokens": (sum(p for p, _ in prompt_tok) / len(prompt_tok)) if prompt_tok else None,
                           "mean_estimated_tokens": (sum(e for _, e in prompt_tok) / len(prompt_tok)) if prompt_tok else None,
                           "max_actual_tokens": max([p for p, _ in prompt_tok], default=None),
                           "chars_per_token_used": cfg.cpt}
    if cfg.canary:
        bad = [r for r in records if r.get("foreign_secrets")]
        missing = [r for r in records if r.get("ok") and r.get("canary_ok") is False]
        summ["canary"] = {"requests_with_foreign_secret": len(bad), "requests_without_own_code": len(missing),
                          "contaminated": [{"agent": r["agent"], "turn": r["turn"], "foreign": r["foreign_secrets"]} for r in bad][:20]}
    if samplers and any(s.name == "metrics" for s in samplers):
        series = scrape.summarize_metrics(metrics_path)
        summ["server_metrics"] = scrape.metrics_headline(series)
        with open(os.path.join(out_dir, "metrics-series.json"), "w") as f:
            json.dump(list(series.values()), f, indent=1)
    summ["gpu"] = scrape.summarize_gpu(gpu_path, summ["tokens"]["completion"]) if gpu_mode != "off" else None
    summ["gpu_sampler"] = gpu_mode
    srcs = sorted({r.get("queue_source") for r in records if r.get("queue_source")})
    summ["queue_s_source"] = srcs
    if srcs == ["first_event"]:
        notes.append("queue_s is submit to the first SSE event; Basalt sends a role chunk before a request has a slot, "
                     "so against Basalt use --return-progress (queue_s then ends at the first prompt_progress chunk) "
                     "and read basalt_requests_waiting from the metrics")
    summ["notes"] = notes
    summ["config"] = cfg.as_dict()
    with open(os.path.join(out_dir, "summary.json"), "w") as f:
        json.dump(summ, f, indent=1)
    with open(os.path.join(out_dir, "summary.md"), "w") as f:
        f.write(render_md(summ))
    return summ


def _f(x, nd=3):
    return "-" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def render_md(s):
    c = s["cell"]
    r = s["requests"]
    L = [f"# cell {c['name']}  mix={c['mix']}  ({c['agents']} agents x {c['ctx_per_agent']} ctx = {c['total_ctx_positions']} positions)",
         f"requests {r['total']}: ok {r['ok']}, errors {r['errors']} {r['error_kinds']}, cancelled {r['cancelled']} {r['cancel_phase']}",
         f"wall {_f(s['wall_s'], 2)} s, aggregate completion {_f(s['aggregate_completion_tok_s'], 2)} tok/s, "
         f"tokens prompt {s['tokens']['prompt']} cached {s['tokens']['cached']} completion {s['tokens']['completion']}",
         "", "| metric | n | mean | p50 | p95 | p99 | max |", "|---|---|---|---|---|---|---|"]
    for key, unit in (("ttft_s", "s"), ("queue_s", "s"), ("itl_ms", "ms"), ("tpot_ms", "ms"), ("completion_s", "s")):
        p = s[key]
        L.append(f"| {key} | {p['n']} | {_f(p['mean'])} | {_f(p['p50'])} | {_f(p['p95'])} | {_f(p['p99'])} | {_f(p['max'])} |")
    f = s["fairness"]
    L += ["", f"fairness (Jain): tok/s over wall {_f(f['jain_tok_s_over_wall'])}, decode tok/s {_f(f['jain_decode_tok_s'])}, "
              f"prefill tok/s {_f(f['jain_prefill_tok_s'])}", "",
          "| agent | kind | ok/req | completion tok | tok/s over wall | decode tok/s | ttft p50 s |", "|---|---|---|---|---|---|---|"]
    for a, v in s["per_agent"].items():
        L.append(f"| {a} | {v['kind']} | {v['ok']}/{v['requests']} | {v['completion_tokens']} | {_f(v['tok_s_over_wall'], 2)} | "
                 f"{_f(v['decode_tok_s'], 2)} | {_f(v['ttft_s_p50'])} |")
    if s.get("server_metrics"):
        L += ["", "server metrics: " + json.dumps(s["server_metrics"])]
    if s.get("gpu"):
        L += ["", "gpu: " + json.dumps(s["gpu"])]
    if s.get("canary"):
        L += ["", "canary: " + json.dumps(s["canary"])]
    for n in s.get("notes", []):
        L.append("note: " + n)
    return "\n".join(L) + "\n"
