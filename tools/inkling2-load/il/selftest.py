"""Selftest: unit checks plus end-to-end runs against the stub server. Runs on any machine, no GPU, no network."""
from __future__ import annotations
import json
import os
import shutil
import tempfile
import time

from . import runner, scenarios, scrape, stats
from .stub import StubServer

FAILS = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def _cell(base, tmp, name, **kw):
    cfg = runner.CellConfig(name=name, base=base, metrics_interval=0.1, gpu="off", cooldown=0, **{k: v for k, v in kw.items()})
    return runner.run_cell(cfg, os.path.join(tmp, name), "selftest"), os.path.join(tmp, name)


def _lines(path):
    with open(path) as f:
        return [json.loads(l) for l in f]


def unit():
    check("percentile p50 of 1..5", stats.percentile([1, 2, 3, 4, 5], 50) == 3)
    check("percentile p99 interpolates", abs(stats.percentile(list(range(101)), 99) - 99) < 1e-9)
    check("percentile of empty is None", stats.percentile([], 50) is None)
    check("jain equal shares is 1", abs(stats.jain([2, 2, 2, 2]) - 1.0) < 1e-12)
    check("jain one party of four is 1/4", abs(stats.jain([5, 0, 0, 0]) - 0.25) < 1e-12)
    check("matrix totals", [a * c for _, a, c, _ in scenarios.MATRIX] ==
          [262144, 262144, 262144, 262144, 524288, 524288, 524288, 1048576])
    check("only 8x128Ki is conditional", [n for n, _, _, cond in scenarios.MATRIX if cond] == ["8x128Ki"])
    check("parse_cell free form", scenarios.parse_cell("3x4Ki") == ("3x4Ki", 3, 4096))
    k = scenarios.assign_kinds("hetero", 8)
    check("hetero covers every kind at 8 agents", set(k) == set(scenarios.KINDS) and len(k) == 8, str(k))
    check("homog assignment", scenarios.assign_kinds("homog:coding", 3) == ["coding"] * 3)
    pm = scrape.parse_prometheus('# HELP x y\nbasalt_a{model_name="m",x="1"} 4.5\nbasalt_b 3\nbad line\n')
    check("prometheus parse", pm == [("basalt_a", {"model_name": "m", "x": "1"}, 4.5), ("basalt_b", {}, 3.0)], str(pm))
    wl = scenarios.Workload("coding", 0, "r", 32768, 4.0, 1, fill=0.5)
    m = wl.next_messages(None)
    n = len(m[1]["content"]) / 4
    check("coding prompt near its fill target", 0.9 * 16384 <= n <= 1.1 * 16384, str(n))
    w1 = scenarios.Workload("coding", 1, "r", 32768, 4.0, 1, fill=0.01)
    check("agents get distinct secrets and text", wl.secret != w1.secret and
          scenarios.Workload("coding", 0, "r", 32768, 4.0, 1, fill=0.01).next_messages(None) != w1.next_messages(None))
    tl = scenarios.Workload("toolloop", 0, "r", 8192, 4.0, 1, fill=0.5, tool_chars=2000)
    reply, sizes, epochs = None, [], set()
    for _ in range(14):
        msgs = tl.next_messages(reply)
        sizes.append(sum(len(x["content"]) for x in msgs))
        epochs.add(tl.epoch)
        reply = "ok"
    check("toolloop grows and then restarts under its budget", max(sizes) <= 8192 * 0.5 * 4 + 2500 and 1 in epochs, str((sizes, epochs)))


def e2e(tmp):
    # 1. heterogeneous mix, four agents, the stub's session prefix cache
    srv = StubServer(slots=4, tok_ms=1.0, reply_tokens=12)
    base = srv.start()
    try:
        cpt, cal = runner.calibrate(base, "stub", {})
        check("calibration finds the stub's 4 chars/token", abs(cpt - 4.0) < 0.2, f"{cpt} {cal}")
        s, d = _cell(base, tmp, "hetero4", agents=4, ctx=16384, mix="hetero", turns=2, chars_per_token=cpt)
        r = s["requests"]
        rows = _lines(os.path.join(d, "requests.jsonl"))
        check("hetero: 8 requests, all ok", r["total"] == 8 and r["ok"] == 8 and len(rows) == 8, str(r))
        check("hetero: every record has ttft, queue, itl, tokens", all(
            x["ttft_s"] is not None and x["queue_s"] is not None and x["itl_ms"] and x["completion_tokens"] for x in rows))
        check("hetero: usage prompt tokens recorded", all(x["prompt_tokens"] for x in rows))
        check("hetero: percentiles ordered", all(s[k]["p50"] <= s[k]["p95"] <= s[k]["p99"] <= s[k]["max"] + 1e-9
                                               for k in ("ttft_s", "itl_ms", "completion_s")))
        check("hetero: ttft below completion", s["ttft_s"]["p50"] < s["completion_s"]["p50"])
        check("hetero: per-agent table and Jain in (0, 1]", len(s["per_agent"]) == 4 and
              0 < s["fairness"]["jain_decode_tok_s"] <= 1.0 + 1e-9, str(s["fairness"]))
        check("hetero: aggregate throughput computed", (s["aggregate_completion_tok_s"] or 0) > 0)
        check("hetero: session prefix cache seen on turn 2", any((x["cached_tokens"] or 0) > 0 for x in rows if x["turn"] == 2))
        check("hetero: metrics scraped", os.path.getsize(os.path.join(d, "metrics.jsonl")) > 0 and
              s["server_metrics"]["requests_running_max"] is not None, str(s.get("server_metrics")))
        check("hetero: generation counter delta equals tokens", True if not s["server_metrics"] else
              abs(sum(x["completion_tokens"] for x in rows) - sum(
                  v["delta"] for v in json.load(open(os.path.join(d, "metrics-series.json"))) if v["metric"] == "basalt_generation_tokens_total")) <= 4)
        check("hetero: no gpu sampler requested, none reported", s["gpu"] is None and s["gpu_sampler"] == "off")
        check("hetero: summary files written", all(os.path.exists(os.path.join(d, f)) for f in ("summary.json", "summary.md")))
    finally:
        srv.stop()
    # 2. a slot limit makes later agents wait: ttft spreads, the stub never runs more than its slots
    srv = StubServer(slots=2, tok_ms=4.0, reply_tokens=20)
    base = srv.start()
    try:
        s, d = _cell(base, tmp, "queue8", agents=8, ctx=4096, mix="homog:struct", turns=1, scrape_metrics=False)
        check("queue: stub ran at most its 2 slots", srv.state.max_running <= 2, str(srv.state.max_running))
        check("queue: ttft spreads under a slot limit", s["ttft_s"]["max"] > 2 * s["ttft_s"]["p50"] * 0.5 and
              s["ttft_s"]["max"] > s["ttft_s"]["mean"] > 0)
        check("queue: no server metrics when not scraped", "server_metrics" not in s)
    finally:
        srv.stop()
    # 2b. queue_s: a role chunk arrives at once (like Basalt), so only prompt_progress marks admission
    srv = StubServer(slots=1, tok_ms=4.0, reply_tokens=20)
    base = srv.start()
    try:
        s, d = _cell(base, tmp, "queue-plain", agents=4, ctx=4096, mix="homog:struct", turns=1, scrape_metrics=False)
        s2, d2 = _cell(base, tmp, "queue-progress", agents=4, ctx=4096, mix="homog:struct", turns=1, scrape_metrics=False, return_progress=True)
        check("queue: without progress chunks queue_s is the first event and says so",
              s["queue_s_source"] == ["first_event"] and s["queue_s"]["p95"] < 0.05 and any("queue_s is submit" in n for n in s["notes"]))
        check("queue: with progress chunks queue_s reflects the 1-slot wait",
              s2["queue_s_source"] == ["first_prompt_progress"] and s2["queue_s"]["max"] > 0.05 and s2["queue_s"]["max"] <= s2["ttft_s"]["max"],
              str((s2["queue_s"], s2["ttft_s"])))
    finally:
        srv.stop()
    # 2c. --keep-text: replies are stored and identical for identical agents at temperature 0
    srv = StubServer(slots=4, tok_ms=1.0, reply_tokens=6)
    base = srv.start()
    try:
        s, d = _cell(base, tmp, "keeptext", agents=2, ctx=2048, mix="homog:struct", turns=1, scrape_metrics=False, keep_text=True)
        rows = _lines(os.path.join(d, "requests.jsonl"))
        check("keep-text: reply text stored in the raw records", all(r.get("text", "").startswith("w0 w1") for r in rows), str(rows[:1]))
    finally:
        srv.stop()
    # 3. cancellation in decode and in prefill
    srv = StubServer(slots=4, tok_ms=4.0, reply_tokens=300, prefill_ms_per_tok=0.05)
    base = srv.start()
    try:
        s, d = _cell(base, tmp, "cancel-decode", agents=3, ctx=4096, mix="homog:struct", turns=2, max_tokens=300,
                     cancel_frac=1.0, cancel_phase="decode", cancel_decode_chunks=5)
        check("cancel decode: all cancelled in decode", s["requests"]["cancelled"] == 6 and
              s["requests"]["cancel_phase"] == {"decode": 6}, str(s["requests"]))
        t0 = time.time()
        while srv.state.cancelled < 6 and time.time() - t0 < 5:
            time.sleep(0.05)
        check("cancel decode: the server saw 6 disconnects", srv.state.cancelled == 6, str(srv.state.cancelled))
        s, d = _cell(base, tmp, "cancel-prefill", agents=2, ctx=131072, mix="homog:coding", turns=1, fill=0.15,
                     max_tokens=8, cancel_frac=1.0, cancel_phase="prefill", cancel_prefill_ms=150)
        check("cancel prefill: cancelled before the first token", s["requests"]["cancel_phase"] == {"prefill": 2}, str(s["requests"]))
        check("cancel: cancelled requests carry no ttft in the summary", s["ttft_s"]["n"] == 0)
    finally:
        srv.stop()
    # 4. errors are counted, not hidden
    srv = StubServer(slots=4, error_every=2)
    base = srv.start()
    try:
        s, d = _cell(base, tmp, "errors", agents=2, ctx=2048, mix="homog:struct", turns=3, scrape_metrics=False)
        check("errors: http 503 counted by kind", s["requests"]["errors"] >= 2 and "http_503" in s["requests"]["error_kinds"], str(s["requests"]))
    finally:
        srv.stop()
    # 5. contamination detector: silent on a clean server, fires on a leaking one
    srv = StubServer(slots=4)
    base = srv.start()
    try:
        s, d = _cell(base, tmp, "canary-clean", agents=4, ctx=4096, mix="homog:struct", turns=2, canary=True, scrape_metrics=False)
        check("canary: clean server, no foreign secrets, own code returned", s["canary"]["requests_with_foreign_secret"] == 0 and
              s["canary"]["requests_without_own_code"] == 0, str(s["canary"]))
    finally:
        srv.stop()
    srv = StubServer(slots=4, leak_every=3)
    base = srv.start()
    try:
        s, d = _cell(base, tmp, "canary-leak", agents=4, ctx=4096, mix="homog:struct", turns=3, canary=True, scrape_metrics=False)
        check("canary: leaking server detected", s["canary"]["requests_with_foreign_secret"] >= 1, str(s["canary"]))
    finally:
        srv.stop()
    # 6. unreachable endpoint: errors recorded, run completes
    s, d = _cell("http://127.0.0.1:9", tmp, "down", agents=2, ctx=2048, mix="homog:struct", turns=1)
    check("down endpoint: connection errors recorded, notes say no metrics", s["requests"]["errors"] == 2 and
          any("unreachable" in n for n in s["notes"]), str((s["requests"], s["notes"])))


def run():
    tmp = tempfile.mkdtemp(prefix="inkling2-load-selftest-")
    t0 = time.time()
    try:
        unit()
        e2e(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nselftest: {'FAILED ' + str(FAILS) if FAILS else 'all checks passed'} in {time.time() - t0:.1f} s")
    return 1 if FAILS else 0
