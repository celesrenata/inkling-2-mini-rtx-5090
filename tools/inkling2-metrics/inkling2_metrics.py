#!/usr/bin/env python3
"""inkling2-metrics: a stdlib Prometheus sidecar for what Basalt's own /metrics?format=prometheus does not expose.

It reads three sources and exports `inkling2_*` metrics on its own port:
  * Basalt GET /metrics (JSON)  and GET /slots (JSON), numeric fields only, picked by name (see ALLOWED below);
  * nvidia-smi --query-gpu (power, for energy integration) and nvidia-smi dmon -s t (PCIe MB/s, integrated to bytes).

Privacy: the sidecar never requests /api/monitor, /api/logs or any request body (serve/monitor.py keeps prompts,
outputs and tool arguments there). From the JSON it copies only the numeric fields named in this file; strings
reach a label only through `_label()` (short identifier charset, else "other") or an allow-list (finish reasons).
Request ids, paths and model text never become labels. `--selftest` proves this with canary strings.

Usage:  inkling2_metrics.py --basalt http://127.0.0.1:8080 --listen 0.0.0.0:9109   (BASALT_API_KEY env for a key)
        inkling2_metrics.py --selftest                                              (no network, no GPU)
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FINISH = ("stop", "length", "error", "cancel", "disconnect")
TOKEN_BUCKETS = (128, 512, 2048, 8192, 16384, 32768, 65536, 131072, 262144, 524288, 1048576)
OUT_BUCKETS = (16, 64, 256, 1024, 4096, 16384, 65536)
ENERGY_BUCKETS = (10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000)
SEEN_MAX = 4096
SAMPLES_MAX = 20000
_LABEL = re.compile(r"^[A-Za-z0-9_.:\-]{1,64}$")


def _label(v) -> str:
    s = str(v)
    return s if _LABEL.match(s) else "other"


def _num(v):
    """A finite float from a JSON number, else None (strings, bools and null never pass)."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    return float(v)


def _fmt(v: float) -> str:
    return str(int(v)) if float(v).is_integer() and abs(v) < 1e15 else repr(float(v))


class Hist:
    def __init__(self, bounds):
        self.bounds, self.counts, self.sum, self.n = tuple(bounds), [0] * len(bounds), 0.0, 0

    def observe(self, v: float) -> None:
        self.sum += v
        self.n += 1
        i = bisect.bisect_left(self.bounds, v)
        for j in range(i, len(self.bounds)):
            self.counts[j] += 1


class Registry:
    def __init__(self):
        self.meta: dict[str, tuple[str, str]] = {}
        self.rows: dict[str, list[str]] = {}

    def _add(self, name, kind, help_text):
        if name not in self.meta:
            self.meta[name] = (kind, help_text)
            self.rows[name] = []

    @staticmethod
    def _l(labels):
        return "{" + ",".join(f'{k}="{v}"' for k, v in labels) + "}" if labels else ""

    def sample(self, name, kind, help_text, value, labels=()):
        self._add(name, kind, help_text)
        self.rows[name].append(f"{name}{self._l(labels)} {_fmt(value)}")

    def hist(self, name, help_text, h: Hist, labels=()):
        self._add(name, "histogram", help_text)
        for b, c in zip(h.bounds, h.counts):
            self.rows[name].append(f"{name}_bucket{self._l(list(labels) + [('le', _fmt(b))])} {c}")
        self.rows[name].append(f"{name}_bucket{self._l(list(labels) + [('le', '+Inf')])} {h.n}")
        self.rows[name].append(f"{name}_sum{self._l(labels)} {_fmt(h.sum)}")
        self.rows[name].append(f"{name}_count{self._l(labels)} {h.n}")

    def render(self) -> str:
        out = []
        for name, (kind, help_text) in self.meta.items():
            out += [f"# HELP {name} {help_text}", f"# TYPE {name} {kind}", *self.rows[name]]
        return "\n".join(out) + "\n"


# ------------------------------------------------------------------ nvidia-smi parsing
def parse_smi_query(text: str) -> list[dict]:
    """`nvidia-smi --query-gpu=index,power.draw,utilization.gpu,memory.used,memory.total,temperature.gpu
    --format=csv,noheader,nounits` -> [{index, power_w, util, mem_used_mib, mem_total_mib, temp_c}] (bad cells skipped)."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.split(",")]
        if len(cells) != 6 or not cells[0].isdigit():
            continue
        vals = []
        for c in cells[1:]:
            try:
                vals.append(float(c))
            except ValueError:
                vals.append(None)
        rows.append(dict(index=int(cells[0]), power_w=vals[0], util=vals[1], mem_used_mib=vals[2],
                         mem_total_mib=vals[3], temp_c=vals[4]))
    return rows


def parse_smi_dmon(text: str) -> dict[int, tuple[float, float]]:
    """`nvidia-smi dmon -s t -c 1` -> {gpu: (rx_MBps, tx_MBps)}. Header lines start with '#'."""
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts or parts[0].startswith("#") or len(parts) < 3 or not parts[0].isdigit():
            continue
        try:
            out[int(parts[0])] = (float(parts[1]), float(parts[2]))
        except ValueError:
            continue
    return out


# ------------------------------------------------------------------ energy
def integrate(samples: list[tuple[float, float]], t0: float, t1: float, share=None) -> float:
    """Joules between t0 and t1 from (time, watts) samples, linear between samples. `share(t)` divides each
    segment's energy by the number of tasks active at its midpoint (None: no sharing). Returns 0 outside coverage."""
    total = 0.0
    for (ta, wa), (tb, wb) in zip(samples, samples[1:]):
        lo, hi = max(ta, t0), min(tb, t1)
        if hi <= lo or tb <= ta:
            continue
        wlo = wa + (wb - wa) * (lo - ta) / (tb - ta)
        whi = wa + (wb - wa) * (hi - ta) / (tb - ta)
        e = (wlo + whi) / 2 * (hi - lo)
        total += e / (share((lo + hi) / 2) if share else 1)
    return total


class State:
    """Everything the exporter holds; update_* are called by the poll loop (or the selftest), render() by HTTP."""

    def __init__(self):
        self.lock = threading.Lock()
        self.energy_j: dict[int, float] = {}
        self.pcie_bytes: dict[int, list[float]] = {}
        self.last_power: dict[int, tuple[float, float]] = {}
        self.total_power: list[tuple[float, float]] = []
        self.gpu_now: dict[int, dict] = {}
        self.slots: list[dict] = []
        self.gpus_basalt: list[dict] = []
        self.model = "default"
        self.seen: dict[str, None] = {}
        self.primed = False
        self.first_sample = None
        self.h_prompt, self.h_out, self.h_energy = Hist(TOKEN_BUCKETS), Hist(OUT_BUCKETS), Hist(ENERGY_BUCKETS)
        self.task_energy_j = 0.0
        self.tasks = {k: 0 for k in FINISH}
        self.tasks_unattributed = 0
        self.errors: dict[str, int] = {"nvidia_smi": 0, "basalt_metrics": 0, "basalt_slots": 0}
        self.up = {"nvidia_smi": 0, "basalt_metrics": 0, "basalt_slots": 0}

    # -- GPU
    def update_smi(self, rows: list[dict], pcie: dict[int, tuple[float, float]], now: float) -> None:
        with self.lock:
            if self.first_sample is None:
                self.first_sample = now
            total = 0.0
            for r in rows:
                i = r["index"]
                self.gpu_now[i] = r
                p = r["power_w"]
                if p is None:
                    continue
                total += p
                prev = self.last_power.get(i)
                if prev and now > prev[0]:
                    self.energy_j[i] = self.energy_j.get(i, 0.0) + (prev[1] + p) / 2 * (now - prev[0])
                else:
                    self.energy_j.setdefault(i, 0.0)
                self.last_power[i] = (now, p)
            if rows:
                self.total_power.append((now, total))
                del self.total_power[:-SAMPLES_MAX]
            dt = now - getattr(self, "_pcie_t", now)
            self._pcie_t = now
            for i, (rx, tx) in pcie.items():
                acc = self.pcie_bytes.setdefault(i, [0.0, 0.0])
                acc[0] += rx * 1e6 * max(dt, 0)
                acc[1] += tx * 1e6 * max(dt, 0)

    # -- Basalt
    def update_basalt(self, metrics: dict | None, slots: list | None, now: float) -> None:
        with self.lock:
            if isinstance(slots, list):
                self.slots = [s for s in slots if isinstance(s, dict)]
            if not isinstance(metrics, dict):
                return
            self.model = _label((metrics.get("engine") or {}).get("model") or "default")
            hw = (metrics.get("hardware") or {}).get("gpus")
            self.gpus_basalt = [g for g in hw if isinstance(g, dict)] if isinstance(hw, list) else []
            reqs = [r for r in (metrics.get("requests") or []) if isinstance(r, dict)]
            visible = [(_num(r.get("time")), _num(r.get("duration_s"))) for r in reqs]
            intervals = [(a, a + d) for a, d in visible if a is not None and d is not None]

            def share(t):
                return max(1, sum(1 for a, b in intervals if a <= t <= b))

            fresh = []
            for r in reqs:
                key = f"{r.get('id')}@{r.get('time')}"
                if key in self.seen:
                    continue
                self.seen[key] = None
                fresh.append(r)
            while len(self.seen) > SEEN_MAX:
                self.seen.pop(next(iter(self.seen)))
            if not self.primed:                # the first poll is history from before this process: not observed
                self.primed = True
                return
            for r in fresh:
                start, dur = _num(r.get("time")), _num(r.get("duration_s"))
                fin = r.get("finish")
                self.tasks[fin if fin in FINISH else "error"] += 1
                if _num(r.get("prompt_tokens")) is not None:
                    self.h_prompt.observe(_num(r["prompt_tokens"]))
                if _num(r.get("output_tokens")) is not None:
                    self.h_out.observe(_num(r["output_tokens"]))
                covered = (start is not None and dur is not None and self.first_sample is not None
                           and start >= self.first_sample and self.total_power)
                if not covered:
                    self.tasks_unattributed += 1
                    continue
                e = integrate(self.total_power, start, start + dur, share)
                self.h_energy.observe(e)
                self.task_energy_j += e

    # -- output
    def render(self) -> str:
        R = Registry()
        with self.lock:
            for k, v in self.up.items():
                R.sample("inkling2_source_up", "gauge", "1 when the last poll of the source worked.", v, [("source", k)])
            for k, v in self.errors.items():
                R.sample("inkling2_source_errors_total", "counter", "Failed polls by source.", v, [("source", k)])
            for i, j in sorted(self.energy_j.items()):
                R.sample("inkling2_gpu_energy_joules_total", "counter",
                         "GPU board energy integrated from nvidia-smi power.draw (trapezoid, sidecar uptime).", j,
                         [("gpu", str(i))])
            for i, (rx, tx) in sorted(self.pcie_bytes.items()):
                R.sample("inkling2_gpu_pcie_bytes_total", "counter",
                         "PCIe bytes integrated from nvidia-smi dmon MB/s samples (estimate).", rx, [("gpu", str(i)), ("direction", "rx")])
                R.sample("inkling2_gpu_pcie_bytes_total", "counter", "", tx, [("gpu", str(i)), ("direction", "tx")])
            n_ctx_total = used_total = 0.0
            for s in self.slots:
                n_ctx, used = _num(s.get("n_ctx")), _num(s.get("ctx_used"))
                sid = _label(s.get("id", "x"))
                if n_ctx and used is not None:
                    n_ctx_total += n_ctx
                    used_total += used
                    R.sample("inkling2_kv_slot_context_tokens", "gauge", "Tokens held in a slot's KV (ctx_used).", used, [("slot", sid)])
                    R.sample("inkling2_kv_slot_context_ratio", "gauge", "Slot ctx_used over its n_ctx.", used / n_ctx, [("slot", sid)])
                R.sample("inkling2_slot_processing", "gauge", "1 while the slot runs a request.",
                         1 if s.get("is_processing") is True else 0, [("slot", sid)])
                hit = s.get("hit") if isinstance(s.get("hit"), dict) else {}
                for tier in ("vram", "peer", "cpu"):
                    v = _num(hit.get(tier))
                    if v is not None:
                        R.sample("inkling2_expert_lookup_share", "gauge",
                                 "Share of routed-expert lookups served from GPU VRAM, a peer GPU over PCIe, or CPU RAM "
                                 "(1 - vram is the expert-cache miss share).", v, [("slot", sid), ("tier", tier)])
                for key, name in (("lookups_s", "lookups"), ("peer_s", "peer"), ("ram_s", "ram")):
                    v = _num(hit.get(key))
                    if v is not None:
                        R.sample("inkling2_expert_rate_per_second", "gauge", "Expert lookups per second by path.", v,
                                 [("slot", sid), ("path", name)])
            if n_ctx_total:
                R.sample("inkling2_kv_capacity_tokens", "gauge", "Sum of slot n_ctx.", n_ctx_total)
                R.sample("inkling2_kv_used_tokens", "gauge", "Sum of slot ctx_used.", used_total)
                R.sample("inkling2_kv_used_ratio", "gauge", "KV tokens held over slot capacity.", used_total / n_ctx_total)
            for g in self.gpus_basalt:
                gi = _label(g.get("index", "x"))
                slots_n = _num(g.get("expert_slots"))
                if slots_n is not None:
                    R.sample("inkling2_gpu_resident_expert_slots", "gauge", "Expert slots resident in the card's VRAM.", slots_n, [("gpu", gi)])
                h2d = _num(g.get("h2d_gbps"))
                if h2d is not None:
                    R.sample("inkling2_gpu_h2d_measured_gbps", "gauge", "Engine's measured host-to-device link rate.", h2d, [("gpu", gi)])
                parts = g.get("vram_parts") if isinstance(g.get("vram_parts"), dict) else {}
                for part in ("experts", "kv", "other"):
                    v = _num(parts.get(part))
                    if v is not None:
                        R.sample("inkling2_gpu_vram_part_bytes", "gauge", "VRAM split reported by the engine.", v, [("gpu", gi), ("part", part)])
            for k, v in self.tasks.items():
                R.sample("inkling2_tasks_observed_total", "counter", "Finished requests seen by the sidecar, by finish reason.", v,
                         [("finish_reason", k)])
            R.sample("inkling2_tasks_unattributed_total", "counter",
                     "Finished requests with no power samples covering them (no energy figure).", self.tasks_unattributed)
            R.sample("inkling2_task_energy_joules_total", "counter", "Sum of per-task energy (shared across overlapping tasks).",
                     self.task_energy_j)
            R.hist("inkling2_request_prompt_tokens", "Prompt tokens per finished request (context distribution).", self.h_prompt)
            R.hist("inkling2_request_output_tokens", "Output tokens per finished request.", self.h_out)
            R.hist("inkling2_task_energy_joules", "Gross GPU energy per finished request, split across requests that overlap it.", self.h_energy)
        return R.render()


# ------------------------------------------------------------------ polling
def _get_json(url: str, key: str | None, timeout: float = 5.0):
    req = urllib.request.Request(url, headers={"Accept": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=True).stdout


def poll_once(st: State, basalt: str, key: str | None, smi: str, fetch=_get_json, run=_run, clock=time.time) -> None:
    now = clock()
    try:
        rows = parse_smi_query(run([smi, "--query-gpu=index,power.draw,utilization.gpu,memory.used,memory.total,temperature.gpu",
                                    "--format=csv,noheader,nounits"]))
        try:
            pcie = parse_smi_dmon(run([smi, "dmon", "-s", "t", "-c", "1"]))
        except Exception:
            pcie = {}
        st.update_smi(rows, pcie, now)
        st.up["nvidia_smi"] = 1
    except Exception:
        st.up["nvidia_smi"] = 0
        st.errors["nvidia_smi"] += 1
    metrics = slots = None
    for name, path in (("basalt_metrics", "/metrics"), ("basalt_slots", "/slots")):
        try:
            got = fetch(basalt.rstrip("/") + path, key)
            metrics, slots = (got, slots) if name == "basalt_metrics" else (metrics, got)
            st.up[name] = 1
        except Exception:
            st.up[name] = 0
            st.errors[name] += 1
    st.update_basalt(metrics, slots, now)


def serve(st: State, listen: str) -> None:
    host, _, port = listen.rpartition(":")

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] != "/metrics":
                self.send_error(404)
                return
            body = st.render().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    ThreadingHTTPServer((host or "127.0.0.1", int(port)), H).serve_forever()


# ------------------------------------------------------------------ selftest
CANARY = "CANARY_PROMPT_TEXT_9f3a"
SMI_Q = "0, 400.0, 90, 30000, 32607, 70\n1, 100.00, 10, 1000, 32607, 40\n"
SMI_DMON = "# gpu rxpci txpci\n# Idx MB/s MB/s\n    0  2000  500\n    1  [N/A]  [N/A]\n"


def selftest() -> int:
    fails = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)

    check(parse_smi_query(SMI_Q)[0]["power_w"] == 400.0 and len(parse_smi_query(SMI_Q)) == 2, "smi query parse")
    check(parse_smi_query("0, [N/A], 1, 2, 3, 4\n")[0]["power_w"] is None, "smi N/A")
    check(parse_smi_dmon(SMI_DMON) == {0: (2000.0, 500.0)}, "dmon parse")
    check(abs(integrate([(0, 100), (10, 100)], 2, 7) - 500) < 1e-9, "integrate constant")
    check(abs(integrate([(0, 0), (10, 100)], 0, 10) - 500) < 1e-9, "integrate ramp")
    check(abs(integrate([(0, 100), (10, 100)], 0, 10, lambda t: 2) - 500) < 1e-9, "integrate shared by 2")

    clock = [1000.0]
    st = State()
    # request ids and strings in the Basalt JSON carry canaries in every place a prompt could leak
    def metrics(reqs):
        return {"engine": {"model": "inkling2 bad label!", "note": CANARY},
                "requests": reqs, "input": CANARY, "monitor": {"output": CANARY},
                "hardware": {"gpus": [{"index": 0, "name": CANARY, "expert_slots": 1200, "h2d_gbps": 24.5,
                                       "vram_parts": {"experts": 2e10, "kv": 3e9, "other": "x" + CANARY}}]}}

    def req(i, start, dur, finish="stop"):
        return {"id": f"r_{i:04d}", "path": CANARY, "time": start, "duration_s": dur, "finish": finish,
                "prompt_tokens": 3000, "output_tokens": 200, "prompt": CANARY, "tool_calls": [{"arguments": CANARY}]}
    slots = [{"id": 0, "n_ctx": 1000, "ctx_used": 250, "is_processing": True, "path": CANARY, "model": CANARY,
              "hit": {"vram": 0.8, "peer": 0.1, "cpu": 0.1, "lookups_s": 100, "peer_s": 10, "ram_s": 10}},
             {"id": 1, "n_ctx": 1000, "ctx_used": 750, "is_processing": False}]
    state = {"reqs": [req(1, 900.0, 5.0)]}   # history before this process: primes, not observed

    def fetch(url, key):
        return slots if url.endswith("/slots") else metrics(state["reqs"])

    def run(cmd):
        return SMI_DMON if "dmon" in cmd else SMI_Q
    poll_once(st, "http://x", None, "nvidia-smi", fetch, run, lambda: clock[0])
    clock[0] += 10
    state["reqs"] = [req(2, 1000.0, 10.0), req(1, 900.0, 5.0)]     # r2 ran over the whole 10 s, 500 W gross
    poll_once(st, "http://x", None, "nvidia-smi", fetch, run, lambda: clock[0])
    out = st.render()
    check(CANARY not in out, "canary leaked into output")
    check('inkling2_gpu_energy_joules_total{gpu="0"} 4000' in out, "gpu0 energy 400W*10s")
    check('inkling2_gpu_energy_joules_total{gpu="1"} 1000' in out, "gpu1 energy 100W*10s")
    check("inkling2_task_energy_joules_total 5000" in out, "task energy 500W*10s")
    check("inkling2_task_energy_joules_count 1" in out, "one task observed (r1 primed, not counted)")
    check('inkling2_tasks_observed_total{finish_reason="stop"} 1' in out, "task finish count")
    check("inkling2_kv_used_ratio 0.5" in out, "kv used ratio")
    check('inkling2_kv_slot_context_ratio{slot="1"} 0.75' in out, "slot ratio")
    check('inkling2_expert_lookup_share{slot="0",tier="vram"} 0.8' in out, "expert share")
    check('inkling2_gpu_resident_expert_slots{gpu="0"} 1200' in out, "resident experts")
    check('inkling2_gpu_pcie_bytes_total{gpu="0",direction="rx"} 2e+10' in out or
          'inkling2_gpu_pcie_bytes_total{gpu="0",direction="rx"} 20000000000' in out, "pcie bytes")
    check('inkling2_request_prompt_tokens_bucket{le="2048"} 0' in out and
          'inkling2_request_prompt_tokens_bucket{le="8192"} 1' in out, "prompt histogram")
    check('part="other"' not in out, "string-valued vram part dropped")
    # an overlapping request halves the shared segment
    state["reqs"] = [req(3, 1005.0, 5.0)] + state["reqs"]
    clock[0] += 10
    poll_once(st, "http://x", None, "nvidia-smi", fetch, run, lambda: clock[0])
    check(abs(st.task_energy_j - 6250) < 1e-6, f"overlap sharing: r3 over [1005,1010] at 500 W shared with r2 -> 1250 on top of 5000, got {st.task_energy_j}")
    # every sample line uses an inkling2_ name and labels from the fixed set
    names = set(re.findall(r"^(inkling2_\w+)", st.render(), re.M))
    bad = [ln for ln in st.render().splitlines() if ln and not ln.startswith("#") and not ln.startswith("inkling2_")]
    check(not bad, f"foreign lines {bad}")
    allowed = {"gpu", "slot", "tier", "path", "part", "direction", "source", "finish_reason", "le"}
    labels = set(re.findall(r'(\w+)="', "\n".join(ln for ln in st.render().splitlines() if not ln.startswith("#"))))
    check(labels <= allowed, f"unexpected label keys {labels - allowed}")
    # failures degrade to source_up 0, never raise
    st2 = State()
    poll_once(st2, "http://x", None, "nvidia-smi", lambda u, k: (_ for _ in ()).throw(OSError()),
              lambda c: (_ for _ in ()).throw(OSError()), lambda: 1.0)
    check('inkling2_source_up{source="basalt_metrics"} 0' in st2.render(), "source down reported")
    print(f"selftest {'FAILED: ' + '; '.join(fails) if fails else 'ok'} ({len(names)} metric families)")
    return 1 if fails else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--basalt", default="http://127.0.0.1:8080")
    ap.add_argument("--listen", default="127.0.0.1:9109")
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--nvidia-smi", default="nvidia-smi")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    st = State()
    threading.Thread(target=serve, args=(st, a.listen), daemon=True).start()
    key = os.environ.get("BASALT_API_KEY")
    while True:
        poll_once(st, a.basalt, key, a.nvidia_smi)
        time.sleep(a.interval)


if __name__ == "__main__":
    sys.exit(main())
