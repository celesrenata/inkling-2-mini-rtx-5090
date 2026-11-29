#!/usr/bin/env python3
"""Read-only workload analyzer for OmniRoute request history (aggregates only).

Sources
  --sqlite FILE      SQLite file (selftest, or a local copy of a SQLite OmniRoute DB)
  --pg               PostgreSQL from PG* environment variables; uses psycopg if
                     importable, else the `psql` CLI. Every session is READ ONLY.
  --artifact-tar F   optional tar stream (F or "-") of OmniRoute call_log artifact
                     JSON files, scanned in memory for tool/structured-output
                     structure. Nothing is written to disk.

Privacy contract: only allow-listed non-content columns are selected. Session and
API-key identifiers are hashed with a per-run random salt and never printed.
The report contains counts, percentiles, histograms and categorical counts with
small buckets (< --k-anon) folded into "other". Message text, tool arguments and
credentials are never read into the report.
"""
import argparse, collections, datetime as dt, hashlib, io, json, math, os, re
import secrets, shutil, subprocess, sys, tarfile

SCHEMA_VERSION = 1
CALL_COLS = ("id", "timestamp", "status", "model", "requested_model", "provider", "combo_name",
             "duration", "tokens_in", "tokens_out", "tokens_cache_read", "tokens_reasoning",
             "ttft_ms", "request_type", "error_type", "session_tag", "api_key_id",
             "correlation_id")
SAFE_SQL = re.compile(r"^\s*(select|with)\b", re.I)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SEP = "\x1f"


# ---------------------------------------------------------------- db access
class Db:
    """Read-only query runner. Only SELECT/WITH statements are accepted."""

    def __init__(self, kind, target=None):
        self.kind, self.target, self.conn = kind, target, None
        if kind == "sqlite":
            import sqlite3
            self.conn = sqlite3.connect("file:%s?mode=ro" % target, uri=True)
            self.conn.execute("PRAGMA query_only=ON")
        elif kind == "pg":
            try:
                import psycopg
                self.conn = psycopg.connect(
                    host=os.environ.get("PGHOST"), port=os.environ.get("PGPORT"),
                    dbname=os.environ.get("PGDATABASE"), user=os.environ.get("PGUSER"),
                    password=os.environ.get("PGPASSWORD"), connect_timeout=15,
                    options="-c default_transaction_read_only=on -c statement_timeout=120000")
                self.conn.read_only = True
            except ImportError:
                if not shutil.which("psql"):
                    raise SystemExit("need psycopg or the psql CLI for --pg")
                self.kind = "psql"

    def rows(self, sql):
        if not SAFE_SQL.match(sql) or ";" in sql.rstrip().rstrip(";"):
            raise ValueError("only a single SELECT is allowed")
        if self.kind == "sqlite":
            return self.conn.execute(sql).fetchall()
        if self.kind == "pg":
            with self.conn.cursor() as cur:
                cur.execute(sql)
                out = cur.fetchall()
            self.conn.rollback()
            return out
        env = dict(os.environ, PGOPTIONS="-c default_transaction_read_only=on "
                   "-c statement_timeout=120000")
        res = subprocess.run(["psql", "-X", "-A", "-t", "-F", SEP, "-v", "ON_ERROR_STOP=1",
                              "-c", sql], env=env, capture_output=True, text=True, timeout=300)
        if res.returncode:
            raise RuntimeError("psql failed: " + res.stderr.strip().splitlines()[-1][:200])
        return [tuple(None if f == "" else f for f in ln.split(SEP))
                for ln in res.stdout.splitlines() if ln]


def to_num(v):
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None


def parse_ts(s):
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


# ---------------------------------------------------------------- statistics
def pct(vals, qs=(50, 90, 99)):
    s = sorted(vals)
    out = {}
    for q in qs:
        if not s:
            out["p%g" % q] = None
            continue
        pos = (len(s) - 1) * q / 100.0
        lo, hi = int(math.floor(pos)), int(math.ceil(pos))
        out["p%g" % q] = round(s[lo] + (s[hi] - s[lo]) * (pos - lo), 3)
    return out


def summary(vals, qs=(5, 25, 50, 75, 90, 95, 99)):
    if not vals:
        return {"n": 0}
    d = {"n": len(vals), "min": min(vals), "max": max(vals),
         "mean": round(sum(vals) / len(vals), 3)}
    d.update(pct(vals, qs))
    return d


def log2_hist(vals):
    """Counts per bucket [2^k, 2^(k+1)); key '0' holds values <= 0."""
    h = collections.Counter()
    for v in vals:
        h["0" if v <= 0 else str(1 << int(math.log2(v)))] += 1
    return {k: h[k] for k in sorted(h, key=int)}


def k_anon(counter, k):
    out, other = {}, 0
    for key, n in counter.most_common():
        if n >= k:
            out[str(key)] = n
        else:
            other += n
    if other:
        out["other"] = other
    return out


def qtable(vals, n=21):
    """Quantile table: n points spanning the 0th..99th percentile (the top 1% is left
    out so a single extreme value cannot dominate means when the table is resampled)."""
    if not vals:
        return []
    s = sorted(vals)
    return [s[min(len(s) - 1, int(round(i * 0.99 * (len(s) - 1) / (n - 1))))] for i in range(n)]


def burst_max(starts, w):
    best, j = 0, 0
    for i, t in enumerate(starts):
        while starts[j] < t - w:
            j += 1
        best = max(best, i - j + 1)
    return best


# ---------------------------------------------------------------- analyses
def load_rows(db, since, model_re, k):
    sql = "select %s from call_logs where timestamp >= '%s' order by timestamp" % (
        ", ".join(CALL_COLS), since)
    rows = []
    for r in db.rows(sql):
        d = dict(zip(CALL_COLS, r))
        for c in ("status", "duration", "tokens_in", "tokens_out", "tokens_cache_read",
                  "tokens_reasoning", "ttft_ms"):
            d[c] = to_num(d[c])
        d["ts"] = parse_ts(d["timestamp"])
        rows.append(d)
    rows = [r for r in rows if r["ts"] is not None]
    pat = re.compile(model_re, re.I)
    sel = [r for r in rows if r["model"] and pat.search(r["model"])
           and r["model"] != "connection-test"]
    return rows, sel


def hash_id(salt, v):
    return None if v is None else hashlib.sha256((salt + str(v)).encode()).hexdigest()[:10]


def overview(rows, sel, k):
    ts = [r["ts"] for r in rows]
    return {
        "rows_total": len(rows), "rows_selected": len(sel),
        "window_utc": [dt.datetime.fromtimestamp(min(ts), dt.timezone.utc).isoformat(),
                       dt.datetime.fromtimestamp(max(ts), dt.timezone.utc).isoformat()] if ts else None,
        "window_days": round((max(ts) - min(ts)) / 86400, 3) if ts else 0,
        "rows_by_provider_model": k_anon(collections.Counter(
            "%s|%s" % (r["provider"], r["model"]) for r in rows), k),
        "selected_by_requested_model": k_anon(collections.Counter(
            r["requested_model"] for r in sel), k),
        "selected_by_combo": k_anon(collections.Counter(r["combo_name"] for r in sel), k),
        "selected_by_request_type": k_anon(collections.Counter(r["request_type"] for r in sel), k),
        "selected_with_session_tag": sum(1 for r in sel if r["session_tag"]),
    }


def tokens(sel, k):
    ok = [r for r in sel if r["tokens_in"] is not None and r["tokens_out"] is not None]
    tin = [r["tokens_in"] for r in ok]
    tout = [r["tokens_out"] for r in ok]
    ratio = [r["tokens_in"] / r["tokens_out"] for r in ok if r["tokens_out"] > 0]
    reas = [r["tokens_reasoning"] for r in ok if r["tokens_reasoning"] is not None]
    dec = []
    for r in ok:
        if r["duration"] and r["tokens_out"] > 0:
            d = r["duration"] - (r["ttft_ms"] or 0)
            if d > 0:
                dec.append(r["tokens_out"] / (d / 1000.0))
    pre = [r["tokens_in"] / (r["ttft_ms"] / 1000.0) for r in ok
           if r["ttft_ms"] and r["ttft_ms"] > 0 and r["tokens_in"] > 0]
    return {
        "input_tokens": summary(tin), "input_hist_log2": log2_hist(tin),
        "output_tokens": summary(tout), "output_hist_log2": log2_hist(tout),
        "reasoning_tokens_reported": summary(reas),
        "prefill_decode_token_ratio_in_over_out": summary(ratio),
        "total_input_over_total_output": round(sum(tin) / max(1, sum(tout)), 3),
        "observed_decode_tok_s_incl_ttft_excluded": summary(dec),
        "observed_prefill_tok_s_proxy_in_over_ttft": summary(pre),
        "ttft_ms": summary([r["ttft_ms"] for r in ok if r["ttft_ms"]]),
        "duration_ms": summary([r["duration"] for r in ok if r["duration"]]),
        "rows_with_ttft": sum(1 for r in ok if r["ttft_ms"]),
        "input_quantiles_21pt": qtable(tin), "output_quantiles_21pt": qtable(tout),
    }


def arrivals(sel):
    st = [r["ts"] for r in sel]
    if len(st) < 3:
        return {"n": len(st), "note": "too few rows"}
    gaps = [b - a for a, b in zip(st, st[1:])]
    mean = sum(gaps) / len(gaps)
    var = sum((g - mean) ** 2 for g in gaps) / len(gaps)
    t0, t1 = st[0], st[-1]
    nb = max(1, int((t1 - t0) // 60) + 1)
    bins = collections.Counter(int((t - t0) // 60) for t in st)
    counts = [bins.get(i, 0) for i in range(nb)]
    bm = sum(counts) / nb
    bv = sum((c - bm) ** 2 for c in counts) / nb
    hod = collections.Counter(dt.datetime.fromtimestamp(t, dt.timezone.utc).hour for t in st)
    dow = collections.Counter(dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()
                              for t in st)
    return {
        "n": len(st),
        "interarrival_s": summary(gaps),
        "interarrival_cv": round(math.sqrt(var) / mean, 3) if mean else None,
        "interarrival_note": "CV 1.0 = Poisson; > 1 = bursty",
        "per_minute_counts": summary(counts),
        "per_minute_fano_factor": round(bv / bm, 3) if bm else None,
        "fraction_of_minutes_empty": round(counts.count(0) / nb, 4),
        "max_arrivals_in_window": {"1s": burst_max(st, 1), "10s": burst_max(st, 10),
                                   "60s": burst_max(st, 60)},
        "requests_by_utc_hour": {str(h): hod[h] for h in sorted(hod)},
        "requests_by_day": {d: dow[d] for d in sorted(dow)},
        "interarrival_quantiles_s_21pt": qtable(gaps),
    }


def parallel_bursts(sel, salt, gap_s=2.0):
    """Clusters of requests from one session (else one API key) starting within gap_s."""
    by = collections.defaultdict(list)
    for r in sel:
        key = r["session_tag"] or r["api_key_id"]
        if key:
            by[hash_id(salt, key)].append(r["ts"])
    sizes = []
    for ts in by.values():
        ts.sort()
        n = 1
        for a, b in zip(ts, ts[1:]):
            if b - a <= gap_s:
                n += 1
            else:
                sizes.append(n)
                n = 1
        sizes.append(n)
    multi = [s for s in sizes if s > 1]
    return {"gap_s": gap_s, "clusters_total": len(sizes), "clusters_parallel_ge2": len(multi),
            "share_of_clusters_parallel": round(len(multi) / max(1, len(sizes)), 4),
            "parallel_cluster_size": summary(multi),
            "parallel_cluster_size_hist": dict(collections.Counter(min(s, 16) for s in multi))}


def concurrency(sel, salt):
    """Time-weighted overlap. Whether call_logs.timestamp is request start or
    completion is not documented, so both interpretations are computed."""
    out = {}
    for name, sign in (("timestamp_is_start", 1), ("timestamp_is_end", -1)):
        ev = []
        for r in sel:
            if not r["duration"] or r["duration"] <= 0:
                continue
            d = r["duration"] / 1000.0
            a, b = (r["ts"], r["ts"] + d) if sign == 1 else (r["ts"] - d, r["ts"])
            sess = hash_id(salt, r["session_tag"]) if r["session_tag"] else None
            key = hash_id(salt, r["api_key_id"]) if r["api_key_id"] else None
            ev.append((a, 1, sess, key))
            ev.append((b, -1, sess, key))
        ev.sort(key=lambda e: (e[0], e[1]))
        req, ses, keys = 0, collections.Counter(), collections.Counter()
        w = {"req": collections.Counter(), "ses": collections.Counter(), "key": collections.Counter()}
        last = ev[0][0] if ev else 0
        for t, d, s, ky in ev:
            dtm = t - last
            if dtm > 0 and req > 0:
                w["req"][req] += dtm
                w["ses"][len(ses)] += dtm
                w["key"][len(keys)] += dtm
            last = t
            req += d
            for c, v in ((ses, s), (keys, ky)):
                if v is not None:
                    c[v] += d
                    if c[v] <= 0:
                        del c[v]
        res = {}
        for lbl, c in w.items():
            tot = sum(c.values())
            if not tot:
                res[lbl] = {"busy_s": 0}
                continue
            vals = sorted(c)
            cum, p50, p90, p99 = 0, None, None, None
            for v in vals:
                cum += c[v]
                p50 = v if p50 is None and cum >= .5 * tot else p50
                p90 = v if p90 is None and cum >= .9 * tot else p90
                p99 = v if p99 is None and cum >= .99 * tot else p99
            res[lbl] = {"busy_s": round(tot, 1), "max": vals[-1], "p50": p50, "p90": p90, "p99": p99,
                        "time_share_ge2": round(sum(c[v] for v in vals if v >= 2) / tot, 4),
                        "time_share_ge4": round(sum(c[v] for v in vals if v >= 4) / tot, 4)}
        out[name] = {"in_flight_requests": res["req"], "distinct_sessions": res["ses"],
                     "distinct_api_keys": res["key"]}
    return out


def sessions(sel, salt, idle_s=1800):
    by = collections.defaultdict(list)
    for r in sel:
        if r["session_tag"] and r["tokens_in"] is not None:
            by[hash_id(salt, r["session_tag"])].append(r)
    raw_life, raw_len, act_life, act_len, think = [], [], [], [], []
    ratios, deltas, resets, trans = [], [], 0, 0
    pos_b = collections.defaultdict(list)
    first_in, cancel = [], []
    edges = (1, 2, 3, 5, 9, 17, 33, 65, 129, 257)
    for rs in by.values():
        rs.sort(key=lambda r: r["ts"])
        raw_life.append(rs[-1]["ts"] - rs[0]["ts"])
        raw_len.append(len(rs))
        first_in.append(rs[0]["tokens_in"])
        cur = [rs[0]]
        chunks = []
        for a, b in zip(rs, rs[1:]):
            g = b["ts"] - a["ts"]
            think.append(g)
            if g > idle_s:
                chunks.append(cur)
                cur = []
            cur.append(b)
            if a["tokens_in"] > 0:
                trans += 1
                ratios.append(b["tokens_in"] / a["tokens_in"])
                if b["tokens_in"] < 0.5 * a["tokens_in"]:
                    resets += 1
                elif b["tokens_in"] > a["tokens_in"]:
                    deltas.append(b["tokens_in"] - a["tokens_in"])
        chunks.append(cur)
        for c in chunks:
            act_life.append(c[-1]["ts"] - c[0]["ts"])
            act_len.append(len(c))
            for i, r in enumerate(c, 1):
                b = max(e for e in edges if e <= i)
                pos_b[b].append(r["tokens_in"])
    curve = {str(b): {"n": len(v), **pct(v, (50, 90))} for b, v in sorted(pos_b.items())}
    return {
        "sessions_with_tag": len(by),
        "requests_per_session_raw": summary(raw_len),
        "lifetime_s_raw": summary(raw_life),
        "idle_split_s": idle_s, "active_sessions_after_idle_split": len(act_len),
        "requests_per_active_session": summary(act_len),
        "lifetime_s_active": summary(act_life),
        "single_request_active_session_share": round(sum(1 for n in act_len if n == 1) / max(1, len(act_len)), 4),
        "in_session_gap_s": summary(think),
        "first_request_input_tokens": summary(first_in),
        "context_growth_by_request_index": curve,
        "consecutive_input_ratio": summary(ratios),
        "consecutive_transitions": trans,
        "context_reset_share_input_lt_half_prev": round(resets / max(1, trans), 4),
        "new_input_tokens_per_turn_when_growing": summary(deltas),
        "growth_quantiles_21pt": qtable(deltas),
        "first_input_quantiles_21pt": qtable(first_in),
        "active_session_requests_quantiles_21pt": qtable(act_len),
        "think_gap_quantiles_s_21pt": qtable([g for g in think if g <= idle_s]),
    }


def prefix_reuse(sel, salt, ttls=(300, 1800, 10 ** 9)):
    by = collections.defaultdict(list)
    for r in sel:
        if r["session_tag"] and r["tokens_in"]:
            by[(hash_id(salt, r["session_tag"]), r["model"])].append(r)
    res = {}
    for ttl in ttls:
        reuse = tot = 0
        for rs in by.values():
            rs.sort(key=lambda r: r["ts"])
            for a, b in zip(rs, rs[1:]):
                tot += b["tokens_in"]
                if b["ts"] - a["ts"] <= ttl:
                    reuse += min(a["tokens_in"], b["tokens_in"])
            tot += rs[0]["tokens_in"]
        res["ttl_%s" % (("%ds" % ttl) if ttl < 10 ** 9 else "inf")] = round(reuse / max(1, tot), 4)
    cr = [r for r in sel if r["tokens_cache_read"] is not None and r["tokens_in"]]
    obs = [min(1.0, r["tokens_cache_read"] / r["tokens_in"]) for r in cr]
    return {
        "method_proxy": "share of input tokens that equal min(previous input, current input) "
                        "of the same session and model within TTL; assumes the previous "
                        "prompt is a prefix of the next (upper-bound style estimate, ignores "
                        "block alignment and the previous output)",
        "prefix_share_proxy_by_ttl": res,
        "upstream_reported_cache_read": {
            "rows_reporting": len(cr),
            "token_weighted_hit_rate": round(sum(r["tokens_cache_read"] for r in cr) /
                                            max(1, sum(r["tokens_in"] for r in cr)), 4),
            "per_request_hit_fraction": summary(obs),
            "rows_with_zero_cache_read": sum(1 for r in cr if r["tokens_cache_read"] == 0)}}


def outcomes(sel, k):
    st = collections.Counter(r["status"] for r in sel)
    et = collections.Counter(r["error_type"] for r in sel if r["error_type"])
    canc = [r for r in sel if r["status"] == 499 or (
        r["error_type"] and re.search(r"cancel|abort|client", r["error_type"], re.I))]
    short = [r["duration"] for r in canc if r["duration"]]
    return {"status_counts": k_anon(st, 1), "error_type_counts": k_anon(et, k),
            "success_2xx_share": round(sum(n for s, n in st.items() if s and 200 <= s < 300) /
                                       max(1, len(sel)), 4),
            "cancelled_or_client_abort": len(canc),
            "cancelled_duration_ms": summary(short),
            "cancelled_input_tokens": summary([r["tokens_in"] for r in canc if r["tokens_in"] is not None]),
            "note": "cancellation is inferred from status 499 or an error_type naming cancel/abort/client; "
                    "OmniRoute may record client disconnects otherwise"}


def turn_nodes(db, since):
    """Message-count prefix share from conversation_turn_nodes (hashes only)."""
    sql = ("select conversation_id, first_seen_at, count(*) from conversation_turn_nodes "
           "where conversation_id in (select id from agentic_conversations where last_seen_at >= '%s') "
           "group by conversation_id, first_seen_at order by conversation_id, first_seen_at" % since)
    try:
        rows = db.rows(sql)
    except Exception as e:  # table missing or too slow: report, do not invent
        return {"available": False, "reason": str(e)[:160]}
    conv = collections.defaultdict(list)
    for cid, ts, n in rows:
        conv[cid].append(int(n))
    shares, nreq, msgs = [], [], []
    for batches in conv.values():
        cum = 0
        nreq.append(len(batches))
        for i, n in enumerate(batches):
            if i > 0:
                shares.append(cum / (cum + n))
            cum += n
        msgs.append(cum)
    return {"available": True, "conversations": len(conv),
            "request_batches_per_conversation": summary(nreq),
            "messages_per_conversation": summary(msgs),
            "message_count_prefix_share_per_request": summary(shares),
            "message_count_prefix_share_mean": round(sum(shares) / max(1, len(shares)), 4),
            "note": "each distinct first_seen_at within a conversation is treated as one request; "
                    "a message-count share, not a token share"}


# ---------------------------------------------------------------- artifacts
def _tool_names(tools):
    names = []
    for t in tools or []:
        if isinstance(t, dict):
            n = (t.get("function") or {}).get("name") or t.get("name")
            if isinstance(n, str):
                names.append(n)
    return names


def _resp_calls(resp):
    """Return (tool_call_count, names, finish_reason) from a response body of unknown shape."""
    names, finish = [], None
    if isinstance(resp, str):
        idx = {}
        for ln in resp.splitlines():
            if not ln.startswith("data:") or ln.strip() == "data: [DONE]":
                continue
            try:
                j = json.loads(ln[5:])
            except ValueError:
                continue
            for ch in (j.get("choices") or []):
                finish = ch.get("finish_reason") or finish
                for tc in ((ch.get("delta") or {}).get("tool_calls") or []):
                    i = tc.get("index", 0)
                    n = (tc.get("function") or {}).get("name")
                    if n:
                        idx[i] = n
                    else:
                        idx.setdefault(i, None)
        return len(idx), [n for n in idx.values() if n], finish
    if not isinstance(resp, dict):
        return None, [], None
    for ch in (resp.get("choices") or []):
        finish = ch.get("finish_reason") or finish
        for tc in ((ch.get("message") or {}).get("tool_calls") or []):
            n = (tc.get("function") or {}).get("name")
            names.append(n) if n else None
            if not n:
                names.append("?")
    for blk in (resp.get("content") or []):
        if isinstance(blk, dict) and blk.get("type") == "tool_use" and isinstance(blk.get("name"), str):
            names.append(blk["name"])
    for it in (resp.get("output") or []):
        if isinstance(it, dict) and it.get("type") == "function_call" and isinstance(it.get("name"), str):
            names.append(it["name"])
    return len(names), names, finish


def scan_artifacts(fileobj, since_day, ids, k):
    ids = set(ids) if ids is not None else None
    C = collections.Counter
    n = parsed = 0
    nm_off, nm_call = C(), C()
    stats = {"stream": C(), "response_format": C(), "tool_choice": C(), "thinking": C(),
             "body_keys": C(), "finish_reason": C(), "tool_result_last": C(), "has_tools": C()}
    n_tools, n_msgs, n_calls, n_toolmsgs, max_tok = [], [], [], [], []
    calls_given_tools = []
    with tarfile.open(fileobj=fileobj, mode="r|") as tf:
        for m in tf:
            if not m.isfile() or not m.name.endswith(".json"):
                continue
            parts = m.name.lstrip("./").split("/")
            if len(parts) > 1 and DATE_RE.match(parts[-2]) and parts[-2] < since_day:
                continue
            f = tf.extractfile(m)
            try:
                j = json.loads(f.read())
            except ValueError:
                continue
            n += 1
            sm = j.get("summary") or {}
            if ids is not None and sm.get("id") not in ids:
                continue
            body = j.get("requestBody")
            if not isinstance(body, dict):
                continue
            parsed += 1
            for key in body:
                stats["body_keys"][key] += 1
            msgs = body.get("messages") if isinstance(body.get("messages"), list) else []
            tools = body.get("tools") if isinstance(body.get("tools"), list) else []
            n_tools.append(len(tools))
            n_msgs.append(len(msgs))
            n_toolmsgs.append(sum(1 for x in msgs if isinstance(x, dict) and x.get("role") == "tool"))
            stats["tool_result_last"]["true" if msgs and isinstance(msgs[-1], dict)
                                      and msgs[-1].get("role") == "tool" else "false"] += 1
            stats["has_tools"]["true" if tools else "false"] += 1
            for nme in set(_tool_names(tools)):
                nm_off[nme] += 1
            stats["stream"][str(bool(body.get("stream")))] += 1
            rf = body.get("response_format")
            stats["response_format"][rf.get("type", "other") if isinstance(rf, dict) else "none"] += 1
            tc = body.get("tool_choice")
            stats["tool_choice"][tc if isinstance(tc, str) else ("object" if tc else "none")] += 1
            ck = body.get("chat_template_kwargs")
            thk = body.get("thinking") or (ck.get("enable_thinking") if isinstance(ck, dict) else None) \
                or body.get("reasoning_effort")
            stats["thinking"][str(thk) if isinstance(thk, (bool, str)) else ("set" if thk else "unset")] += 1
            mt = body.get("max_completion_tokens") or body.get("max_tokens")
            if isinstance(mt, int):
                max_tok.append(mt)
            cnt, names, fin = _resp_calls(j.get("responseBody"))
            if cnt is not None:
                n_calls.append(cnt)
                if tools:
                    calls_given_tools.append(cnt)
                for nme in names:
                    nm_call[nme] += 1
            if fin:
                stats["finish_reason"][fin] += 1
    cg = calls_given_tools
    return {
        "artifacts_scanned": n, "requests_with_parsed_body": parsed,
        "note": "artifacts exist only for requests with detail_state=ready (a subset); "
                "shares below describe that subset",
        "tools_offered_per_request": summary(n_tools),
        "messages_per_request": summary(n_msgs),
        "tool_role_messages_per_request": summary(n_toolmsgs),
        "last_message_is_tool_result": k_anon(stats["tool_result_last"], 1),
        "requests_with_tools": k_anon(stats["has_tools"], 1),
        "stream": k_anon(stats["stream"], 1),
        "response_format": k_anon(stats["response_format"], 1),
        "tool_choice": k_anon(stats["tool_choice"], 1),
        "thinking_or_reasoning_param": k_anon(stats["thinking"], k),
        "request_body_keys": k_anon(stats["body_keys"], k),
        "requested_max_tokens": summary(max_tok),
        "response_tool_calls_per_response": summary(n_calls),
        "response_tool_calls_per_response_when_tools_offered": summary(cg),
        "share_of_tool_offering_requests_with_tool_call": round(
            sum(1 for c in cg if c > 0) / max(1, len(cg)), 4),
        "parallel_tool_call_responses_ge2": sum(1 for c in n_calls if c >= 2),
        "finish_reason": k_anon(stats["finish_reason"], 1),
        "tools_offered_by_name_top": dict(nm_off.most_common(20)),
        "tools_called_by_name_top": dict(nm_call.most_common(20)),
        "tools_called_per_response_quantiles_21pt": qtable(cg),
        "tools_offered_quantiles_21pt": qtable(n_tools),
    }


# ---------------------------------------------------------------- driver
def analyze(db, since, model_re, k, art=None):
    salt = secrets.token_hex(16)
    rows, sel = load_rows(db, since, model_re, k)
    rep = {"schema_version": SCHEMA_VERSION, "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
           "since": since, "model_regex": model_re, "k_anonymity": k}
    rep["overview"] = overview(rows, sel, k)
    if not sel:
        rep["note"] = "no selected rows"
        return rep
    rep["tokens"] = tokens(sel, k)
    rep["arrivals"] = arrivals(sel)
    rep["parallel_bursts"] = parallel_bursts(sel, salt)
    rep["concurrency"] = concurrency(sel, salt)
    rep["sessions"] = sessions(sel, salt)
    rep["prefix_reuse"] = prefix_reuse(sel, salt)
    rep["prefix_reuse"]["turn_nodes"] = turn_nodes(db, since)
    rep["outcomes"] = outcomes(sel, k)
    if art:
        fo = sys.stdin.buffer if art == "-" else open(art, "rb")
        rep["artifacts"] = scan_artifacts(fo, since[:10], {r["id"] for r in sel}, k)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--sqlite")
    src.add_argument("--pg", action="store_true")
    ap.add_argument("--since", required=True, help="UTC date or timestamp, e.g. 2026-11-22")
    ap.add_argument("--model-regex", default="qwen", help="rows whose model matches are the workload")
    ap.add_argument("--artifact-tar", help="tar of call_log artifacts, or - for stdin")
    ap.add_argument("--k-anon", type=int, default=5)
    ap.add_argument("--out", help="write report JSON here (default stdout)")
    a = ap.parse_args(argv)
    if not re.match(r"^\d{4}-\d{2}-\d{2}([T ][0-9:.]+Z?)?$", a.since):
        raise SystemExit("bad --since")
    db = Db("sqlite", a.sqlite) if a.sqlite else Db("pg")
    rep = analyze(db, a.since, a.model_regex, a.k_anon, a.artifact_tar)
    txt = json.dumps(rep, indent=1, sort_keys=True)
    if a.out:
        with open(a.out, "w") as f:
            f.write(txt + "\n")
    else:
        print(txt)


if __name__ == "__main__":
    main()
