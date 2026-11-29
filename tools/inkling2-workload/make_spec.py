#!/usr/bin/env python3
"""Turn an analyzer report (aggregates only) into a synthetic workload spec, and
optionally expand the spec into a deterministic request trace.

  make_spec.py REPORT.json --out spec.json [--trace trace.jsonl --seed 1 --hours 1]

The spec holds distributions only (quantile tables, probabilities, rates). The
trace holds token counts and timings per synthetic request, no text.
Spec schema: docs/ws-f-workload.md, "Workload spec schema".
"""
import argparse, json, math, random

SPEC_SCHEMA = "inkling2-workload-spec/1"


def need(d, *path):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            raise SystemExit("report lacks %s (data too thin or analyzer stage missing)" % "/".join(path))
        d = d[p]
    return d


def build_spec(rep):
    ov, tk, ar, se = need(rep, "overview"), need(rep, "tokens"), need(rep, "arrivals"), need(rep, "sessions")
    days = max(ov["window_days"], 1e-9)
    hours = ar["requests_by_utc_hour"]
    tot = sum(hours.values()) or 1
    art = rep.get("artifacts") or {}
    ncalls = art.get("response_tool_calls_per_response_when_tools_offered", {})
    spec = {
        "schema": SPEC_SCHEMA,
        "source": {"report_since": rep.get("since"), "window_days": ov["window_days"],
                   "rows_selected": ov["rows_selected"], "model_regex": rep.get("model_regex"),
                   "artifact_requests_parsed": art.get("requests_with_parsed_body")},
        "arrival": {
            "process": "session_start_poisson_by_utc_hour",
            "session_starts_per_day": se["active_sessions_after_idle_split"] / days,
            "hour_weights": [hours.get(str(h), 0) / tot for h in range(24)],
            "global_interarrival_quantiles_s_21pt": ar["interarrival_quantiles_s_21pt"],
            "global_interarrival_cv": ar["interarrival_cv"],
            "parallel_cluster_share": rep["parallel_bursts"]["share_of_clusters_parallel"],
            "parallel_cluster_size_quantiles": rep["parallel_bursts"]["parallel_cluster_size"],
        },
        "session": {
            "requests_quantiles_21pt": se["active_session_requests_quantiles_21pt"],
            "first_input_tokens_quantiles_21pt": se["first_input_quantiles_21pt"],
            "new_input_tokens_per_turn_quantiles_21pt": se["growth_quantiles_21pt"],
            "context_reset_probability": se["context_reset_share_input_lt_half_prev"],
            "think_gap_s_quantiles_21pt": se["think_gap_quantiles_s_21pt"],
            "context_curve_by_request_index_p50_p90": se["context_growth_by_request_index"],
        },
        "request": {
            "input_tokens_quantiles_21pt": tk["input_quantiles_21pt"],
            "output_tokens_quantiles_21pt": tk["output_quantiles_21pt"],
            "prefix_share_by_ttl": rep["prefix_reuse"]["prefix_share_proxy_by_ttl"],
            "tool_call_count_quantiles_21pt": art.get("tools_called_per_response_quantiles_21pt", []),
            "tool_call_probability": art.get("share_of_tool_offering_requests_with_tool_call"),
            "tools_offered_quantiles_21pt": art.get("tools_offered_quantiles_21pt", []),
            "structured_output_share": _structured(art),
            "stream_share": _share(art.get("stream", {}), "True"),
            "cancel_share": rep["outcomes"]["cancelled_or_client_abort"] / max(1, ov["rows_selected"]),
        },
        "unavailable": [k for k, v in (("tool_calls", art), ("structured_output", art)) if not v],
    }
    return spec


def _share(c, key):
    t = sum(c.values())
    return c.get(key, 0) / t if t else None


def _structured(art):
    rf = art.get("response_format")
    if not rf:
        return None
    t = sum(rf.values())
    return (t - rf.get("none", 0)) / t if t else None


def draw(q, rnd):
    """Inverse-CDF draw from a quantile table with linear interpolation."""
    if not q:
        return 0
    x = rnd.random() * (len(q) - 1)
    i = int(x)
    j = min(i + 1, len(q) - 1)
    return q[i] + (q[j] - q[i]) * (x - i)


def make_trace(spec, seed=1, hours=1.0, day_hour=None):
    """Deterministic trace: dicts with t_s, session, idx, input_tokens, prefix_tokens,
    output_tokens, tool_calls, structured, cancel."""
    rnd = random.Random(seed)
    a, s, r = spec["arrival"], spec["session"], spec["request"]
    out, sid = [], 0
    n_h = int(math.ceil(hours))
    for hh in range(n_h):
        h = ((day_hour or 0) + hh) % 24
        span = min(1.0, hours - hh)
        rate = a["session_starts_per_day"] * a["hour_weights"][h] * span
        n = _poisson(rnd, rate)
        for _ in range(n):
            sid += 1
            t = hh * 3600 + rnd.random() * 3600 * span
            nreq = max(1, int(round(draw(s["requests_quantiles_21pt"], rnd))))
            ctx = max(1, int(draw(s["first_input_tokens_quantiles_21pt"], rnd)))
            prev = 0
            for idx in range(nreq):
                if idx:
                    t += max(0.0, draw(s["think_gap_s_quantiles_21pt"], rnd))
                    if rnd.random() < s["context_reset_probability"]:
                        ctx = max(1, int(draw(s["first_input_tokens_quantiles_21pt"], rnd)))
                        prev = 0
                    else:
                        ctx += int(draw(s["new_input_tokens_per_turn_quantiles_21pt"], rnd))
                tc = 0
                if r["tool_call_probability"] and rnd.random() < r["tool_call_probability"]:
                    tc = max(1, int(round(draw(r["tool_call_count_quantiles_21pt"], rnd))))
                out.append({"t_s": round(t, 3), "session": sid, "idx": idx, "input_tokens": ctx,
                            "prefix_tokens": min(prev, ctx), "output_tokens": max(1, int(draw(r["output_tokens_quantiles_21pt"], rnd))),
                            "tool_calls": tc,
                            "structured": bool(r["structured_output_share"] and rnd.random() < r["structured_output_share"]),
                            "cancel": rnd.random() < r["cancel_share"]})
                prev = ctx
    out.sort(key=lambda e: (e["t_s"], e["session"], e["idx"]))
    return out


def _poisson(rnd, lam):
    if lam <= 0:
        return 0
    if lam > 50:
        return max(0, int(round(rnd.gauss(lam, math.sqrt(lam)))))
    l, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rnd.random()
        if p <= l:
            return k
        k += 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--out", required=True)
    ap.add_argument("--trace")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--hours", type=float, default=1.0)
    ap.add_argument("--start-hour-utc", type=int, default=None)
    a = ap.parse_args(argv)
    spec = build_spec(json.load(open(a.report)))
    json.dump(spec, open(a.out, "w"), indent=1, sort_keys=True)
    if a.trace:
        with open(a.trace, "w") as f:
            for e in make_trace(spec, a.seed, a.hours, a.start_hour_utc):
                f.write(json.dumps(e, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
