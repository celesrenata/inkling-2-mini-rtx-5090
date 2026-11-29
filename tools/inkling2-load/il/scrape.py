"""Background samplers: Prometheus /metrics and nvidia-smi (local, or through ssh), written as JSONL."""
from __future__ import annotations
import json
import re
import shutil
import subprocess
import threading
import time

from . import client

_LINE = re.compile(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{([^}]*)\})?\s+(\S+)')
_LABEL = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:[^"\\]|\\.)*)"')


def parse_prometheus(text):
    """Prometheus text format 0.0.4 -> list of (name, {labels}, value). Comments and unparsable lines are skipped."""
    out = []
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        m = _LINE.match(line)
        if not m:
            continue
        try:
            v = float(m.group(4))
        except ValueError:
            continue
        out.append((m.group(1), dict(_LABEL.findall(m.group(3) or "")), v))
    return out


class Sampler(threading.Thread):
    """Calls fn() every `interval` s and appends {"t": seconds since t_zero, ...} lines to a file."""

    def __init__(self, name, interval, fn, path, t_zero):
        super().__init__(daemon=True, name=name)
        self.interval, self.fn, self.path, self.t_zero = interval, fn, path, t_zero
        self.stop_ev = threading.Event()
        self.samples = 0
        self.last_error = None
        self.final = False

    def run(self):
        with open(self.path, "w") as f:
            while True:
                t = time.monotonic() - self.t_zero
                try:
                    rows = self.fn()
                except Exception as e:      # an unreachable endpoint must not end the run
                    rows = []
                    self.last_error = f"{type(e).__name__}: {e}"[:200]
                for r in rows:
                    f.write(json.dumps({"t": round(t, 3), **r}) + "\n")
                    self.samples += 1
                f.flush()
                if self.final:
                    break
                if self.stop_ev.wait(self.interval):
                    self.final = True      # one more sample after the stop request, so the last counters are in

    def stop(self):
        self.stop_ev.set()
        self.join(timeout=10)


def metrics_fn(base, headers=None, timeout=5.0):
    def fn():
        status, text = client.get_text(base, "/metrics", timeout, headers)
        if status != 200:
            raise RuntimeError(f"/metrics HTTP {status}")
        return [{"metric": n, "labels": l, "value": v} for n, l, v in parse_prometheus(text)
                if n.startswith("basalt_") or n.startswith("vllm:") or n.startswith("llamacpp:")]
    return fn


GPU_FIELDS = ("power.draw", "memory.used", "memory.total", "utilization.gpu", "temperature.gpu", "clocks.sm")


def gpu_available(ssh=None):
    if ssh:
        return shutil.which("ssh") is not None
    return shutil.which("nvidia-smi") is not None


def gpu_fn(ssh=None, index=None):
    cmd = ["nvidia-smi", "--query-gpu=index," + ",".join(GPU_FIELDS), "--format=csv,noheader,nounits"]
    if index is not None:
        cmd += ["-i", str(index)]
    if ssh:
        cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", ssh] + cmd

    def fn():
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if p.returncode != 0:
            raise RuntimeError("nvidia-smi: " + (p.stderr.strip() or f"exit {p.returncode}")[:150])
        rows = []
        for line in p.stdout.strip().splitlines():
            parts = [x.strip() for x in line.split(",")]
            if len(parts) != 1 + len(GPU_FIELDS):
                continue
            row = {"gpu": parts[0]}
            for k, v in zip(GPU_FIELDS, parts[1:]):
                try:
                    row[k] = float(v)
                except ValueError:
                    row[k] = None       # "[N/A]"
            rows.append(row)
        return rows
    return fn


def summarize_metrics(path):
    """First/last/max per series of the scraped file; counters become deltas. Series -> dict."""
    first, last, mx = {}, {}, {}
    try:
        f = open(path)
    except OSError:
        return {}
    with f:
        for line in f:
            r = json.loads(line)
            key = r["metric"] + json.dumps(r["labels"], sort_keys=True)
            first.setdefault(key, r)
            last[key] = r
            mx[key] = max(mx.get(key, r["value"]), r["value"])
    out = {}
    for key, r in last.items():
        out[key] = {"metric": r["metric"], "labels": r["labels"], "first": first[key]["value"],
                    "last": r["value"], "max": mx[key], "delta": r["value"] - first[key]["value"]}
    return out


def metrics_headline(series):
    """The numbers a reader wants from a scrape: peak running/waiting, draft acceptance, prefix-cache hits."""
    def one(name, field):
        vals = [s[field] for s in series.values() if s["metric"] == name]
        return sum(vals) if vals else None
    h = {"requests_running_max": None, "requests_waiting_max": None}
    run = [s["max"] for s in series.values() if s["metric"] == "basalt_requests_running"]
    wait = [s["max"] for s in series.values() if s["metric"] == "basalt_requests_waiting"]
    h["requests_running_max"] = max(run) if run else None
    h["requests_waiting_max"] = max(wait) if wait else None
    off, acc = one("basalt_draft_tokens_total", "delta"), one("basalt_draft_tokens_accepted_total", "delta")
    h["draft_tokens_offered"], h["draft_tokens_accepted"] = off, acc
    h["draft_acceptance"] = (acc / off) if off and acc is not None else None
    hit, q = one("basalt_prefix_cache_hit_tokens_total", "delta"), one("basalt_prefix_cache_query_tokens_total", "delta")
    h["prefix_cache_hit_tokens"], h["prefix_cache_query_tokens"] = hit, q
    h["prefix_cache_hit_rate"] = (hit / q) if q and hit is not None else None
    for hist, key in (("basalt_time_to_first_token_seconds", "server_ttft_mean_s"),
                      ("basalt_time_per_output_token_seconds", "server_tpot_mean_s")):
        s, c = one(hist + "_sum", "delta"), one(hist + "_count", "delta")
        h[key] = (s / c) if c else None
    for metric, key in (("basalt_gpu_memory_used_bytes", "gpu_memory_used_bytes_max"),
                        ("basalt_gpu_power_watts", "gpu_power_watts_max")):
        vals = [s["max"] for s in series.values() if s["metric"] == metric]
        h[key] = max(vals) if vals else None
    return h


def summarize_gpu(path, total_completion_tokens):
    rows = []
    try:
        with open(path) as f:
            rows = [json.loads(l) for l in f]
    except OSError:
        pass
    if not rows:
        return None
    out = {"samples": len(rows)}
    by_gpu = {}
    for r in rows:
        by_gpu.setdefault(r["gpu"], []).append(r)
    out["gpus"] = {}
    energy = 0.0
    for g, rs in by_gpu.items():
        pw = [(r["t"], r["power.draw"]) for r in rs if r.get("power.draw") is not None]
        e = 0.0
        for (t1, p1), (t2, p2) in zip(pw, pw[1:]):
            e += 0.5 * (p1 + p2) * (t2 - t1)      # trapezoid, joules
        energy += e
        mem = [r["memory.used"] for r in rs if r.get("memory.used") is not None]
        out["gpus"][g] = {"power_w_mean": (sum(p for _, p in pw) / len(pw)) if pw else None,
                          "power_w_max": max([p for _, p in pw], default=None),
                          "memory_used_mib_max": max(mem, default=None),
                          "util_pct_mean": _mean([r.get("utilization.gpu") for r in rs]),
                          "energy_j_sampled": e}
    out["energy_j_sampled_total"] = energy
    out["j_per_completion_token"] = (energy / total_completion_tokens) if total_completion_tokens else None
    out["note"] = "energy is the trapezoid integral of sampled power: an estimate bounded by the sampling interval"
    return out


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None
