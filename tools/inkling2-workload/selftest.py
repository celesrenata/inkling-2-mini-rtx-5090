#!/usr/bin/env python3
"""Selftest on a synthetic OmniRoute-shaped SQLite DB and synthetic artifacts. No network, no GPU."""
import datetime as dt, io, json, os, random, sqlite3, stat, subprocess, sys, tarfile, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze, make_spec, replay_export  # noqa: E402

CANARY = "CANARY-SECRET-TEXT-9f3a"
T0 = dt.datetime(2026, 11, 20, 8, 0, 0, tzinfo=dt.timezone.utc)


def iso(sec):
    return (T0 + dt.timedelta(seconds=sec)).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def build_db(path, tar_path):
    db = sqlite3.connect(path)
    db.execute("create table call_logs (%s)" % ", ".join(
        c + (" integer" if c in ("status", "duration", "tokens_in", "tokens_out", "tokens_cache_read",
                                 "tokens_reasoning", "ttft_ms") else " text")
        for c in analyze.CALL_COLS))
    db.execute("create table agentic_conversations (id text, last_seen_at text)")
    db.execute("create table conversation_turn_nodes (conversation_id text, first_seen_at text)")
    rnd = random.Random(7)
    rows, tar = [], tarfile.open(tar_path, "w")
    n = 0
    # 6 sessions x 12 turns; context grows 2000 -> ..., one reset; sessions 0/1 overlap in time
    for s in range(6):
        t, ctx = s * 40.0, 2000
        for i in range(12):
            n += 1
            t += 20 + rnd.random() * 10
            if s == 2 and i == 6:
                ctx = 1500
            else:
                ctx += 800
            status = 499 if (s == 3 and i == 4) else 200
            rid = "id%d" % n
            cache = int(ctx * 0.9) if i else 0
            rows.append((rid, iso(t), status, "qwen3-test", "coder", "vllm", "c", 15000,
                         ctx, 300 + i, cache, 0, 1200, "chat", None if status == 200 else "client_abort",
                         "sess%d" % s, "key%d" % (s % 2), "corr%d" % n))
            body = {"model": "m", "stream": i % 2 == 0,
                    "messages": [{"role": "system", "content": CANARY},
                                 {"role": "user", "content": CANARY + str(i)}] + (
                        [{"role": "tool", "content": CANARY}] if i % 3 == 0 else []),
                    "tools": [{"type": "function", "function": {"name": "read_file", "parameters": {"x": CANARY}}},
                              {"type": "function", "function": {"name": "edit", "parameters": {}}}],
                    "response_format": {"type": "json_object"} if i == 1 else None}
            calls = [{"function": {"name": "read_file", "arguments": CANARY}}] * (i % 3)
            art = {"summary": {"id": rid, "model": "qwen3-test", "tokens": {"in": ctx, "out": 300}, "timestamp": iso(t),
                               "duration": 15000, "status": status},
                   "requestBody": body,
                   "responseBody": {"choices": [{"finish_reason": "tool_calls" if calls else "stop",
                                                 "message": {"content": CANARY, "tool_calls": calls}}]}}
            data = json.dumps(art).encode()
            ti = tarfile.TarInfo("2026-11-20/f%d.json" % n)
            ti.size = len(data)
            tar.addfile(ti, io.BytesIO(data))
    # a non-workload row that must be excluded
    rows.append(("ct", iso(5), 200, "connection-test", None, "vllm", None, 10, 5, 1, None, None, None,
                 None, None, None, None, None))
    db.executemany("insert into call_logs values (%s)" % ",".join("?" * len(analyze.CALL_COLS)), rows)
    db.execute("insert into agentic_conversations values ('c1', ?)", (iso(10),))
    for k, c in enumerate((3, 2, 2, 2)):
        for _ in range(c):
            db.execute("insert into conversation_turn_nodes values ('c1', ?)", (iso(k * 10),))
    db.commit()
    db.close()
    tar.close()


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        cls.dbp, cls.tarp = cls.d + "/t.db", cls.d + "/a.tar"
        build_db(cls.dbp, cls.tarp)
        cls.rep = analyze.analyze(analyze.Db("sqlite", cls.dbp), "2026-11-20", "qwen", 1, cls.tarp)

    def test_counts_and_filter(self):
        r = self.rep
        self.assertEqual(r["overview"]["rows_total"], 73)
        self.assertEqual(r["overview"]["rows_selected"], 72)
        self.assertEqual(r["sessions"]["sessions_with_tag"], 6)
        self.assertEqual(r["sessions"]["consecutive_transitions"], 66)
        self.assertEqual(r["sessions"]["context_reset_share_input_lt_half_prev"], round(1 / 66, 4))

    def test_tokens_and_ratio(self):
        t = self.rep["tokens"]
        self.assertEqual(t["input_tokens"]["n"], 72)
        self.assertEqual(t["input_tokens"]["min"], 1500)
        self.assertGreater(t["total_input_over_total_output"], 10)

    def test_cancellation_and_outcomes(self):
        self.assertEqual(self.rep["outcomes"]["cancelled_or_client_abort"], 1)

    def test_concurrency_overlap(self):
        c = self.rep["concurrency"]["timestamp_is_start"]
        self.assertGreaterEqual(c["distinct_sessions"]["max"], 3)  # 15 s calls, sessions 40 s apart
        self.assertGreaterEqual(c["distinct_api_keys"]["max"], 2)

    def test_prefix_reuse(self):
        p = self.rep["prefix_reuse"]
        self.assertGreater(p["prefix_share_proxy_by_ttl"]["ttl_300s"], 0.8)
        self.assertAlmostEqual(p["upstream_reported_cache_read"]["token_weighted_hit_rate"], 0.83, delta=0.06)
        self.assertEqual(p["turn_nodes"]["conversations"], 1)
        self.assertAlmostEqual(p["turn_nodes"]["message_count_prefix_share_per_request"]["mean"],
                               (3 / 5 + 5 / 7 + 7 / 9) / 3, places=3)

    def test_artifacts(self):
        a = self.rep["artifacts"]
        self.assertEqual(a["requests_with_parsed_body"], 72)
        self.assertEqual(a["tools_offered_per_request"]["p50"], 2)
        self.assertEqual(a["response_format"]["json_object"], 6)
        self.assertEqual(a["tools_called_by_name_top"]["read_file"], 72)
        self.assertEqual(a["parallel_tool_call_responses_ge2"], 24)

    def test_no_content_leak(self):
        txt = json.dumps(self.rep)
        self.assertNotIn(CANARY, txt)
        for ident in ("sess0", "key0", "corr1", "id1\""):
            self.assertNotIn(ident, txt)

    def test_read_only_guard(self):
        db = analyze.Db("sqlite", self.dbp)
        with self.assertRaises(ValueError):
            db.rows("delete from call_logs")
        with self.assertRaises(ValueError):
            db.rows("select 1; delete from call_logs")
        with self.assertRaises(Exception):
            db.conn.execute("delete from call_logs")

    def test_spec_and_trace_deterministic(self):
        spec = make_spec.build_spec(self.rep)
        self.assertEqual(spec["schema"], make_spec.SPEC_SCHEMA)
        a = make_spec.make_trace(spec, seed=3, hours=24)
        b = make_spec.make_trace(spec, seed=3, hours=24)
        self.assertEqual(a, b)
        self.assertGreater(len(a), 0)
        self.assertTrue(all(e["prefix_tokens"] <= e["input_tokens"] for e in a))
        self.assertNotIn(CANARY, json.dumps(spec))

    def test_replay_export_sanitized(self):
        out = self.d + "/priv"
        os.makedirs(out, mode=0o700)
        replay_export.main(["--artifact-tar", self.tarp, "--out-dir", out, "--since", "2026-11-20"])
        txt = open(out + "/replay.jsonl").read()
        self.assertNotIn(CANARY, txt)
        self.assertNotIn("id1\"", txt)
        recs = [json.loads(x) for x in txt.splitlines()]
        self.assertEqual(len(recs), 72)
        # identical source messages -> identical synthetic text (prefix sharing kept)
        self.assertEqual(recs[0]["messages"][0]["content"], recs[1]["messages"][0]["content"])
        self.assertTrue(all(tc["arguments"] == "{}" for r in recs for m in r["messages"]
                            for tc in m.get("tool_calls", [])))
        self.assertEqual(stat.S_IMODE(os.stat(out + "/replay.jsonl").st_mode), 0o600)
        bad = self.d + "/open"
        os.makedirs(bad, mode=0o755)
        os.chmod(bad, 0o755)
        with self.assertRaises(SystemExit):
            replay_export.main(["--artifact-tar", self.tarp, "--out-dir", bad])


if __name__ == "__main__":
    unittest.main(verbosity=1)
