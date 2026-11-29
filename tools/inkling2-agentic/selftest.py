#!/usr/bin/env python3
"""Stub-model selftest: scripted OpenAI-compatible HTTP server + throwaway local repo. No network, no GPU."""
import json, os, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness


def call(i, name, args):
    return {"id": "c%d" % i, "type": "function",
            "function": {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}}

FIXED = "def add(a, b):\n    return a + b\n"
SCRIPTS = {
    "good": [[call(1, "list_dir", {"path": "."})], [call(2, "read_file", {"path": "calc.py"})],
             [call(3, "bogus_tool", {})], [call(4, "write_file", "{not json")],
             [call(5, "write_file", {"path": "calc.py", "content": FIXED})],
             [call(6, "run_cmd", {"cmd": "python3 -m unittest -q"})], None],
    "noop": [None],
    "collateral": [[call(1, "write_file", {"path": "calc.py", "content": FIXED}),
                    call(2, "write_file", {"path": "README.md", "content": "vandalised\n"})], None],
}


def make_handler(state):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert req["tools"] and req["messages"]
            script = SCRIPTS[state["mode"]]
            step = sum(1 for m in req["messages"] if m["role"] == "assistant")
            calls = script[step]
            msg = {"role": "assistant", "content": None if calls else "done"}
            if calls:
                msg["tool_calls"] = calls
            plen = sum(len(json.dumps(m)) for m in req["messages"]) // 4
            body = json.dumps({"choices": [{"message": msg}],
                               "usage": {"prompt_tokens": plen, "completion_tokens": 10}}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
    return H


def main():
    tmp = tempfile.mkdtemp(prefix="inkling2-selftest-")
    repo = os.path.join(tmp, "repo")
    os.makedirs(repo)
    files = {"calc.py": "def add(a, b):\n    return a - b\n", "README.md": "calc\n",
             "test_calc.py": "import unittest\nfrom calc import add\nclass T(unittest.TestCase):\n"
                             "    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n"}
    for n, c in files.items():
        open(os.path.join(repo, n), "w").write(c)
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    for c in (["init", "-q"], ["add", "."], ["commit", "-qm", "init"]):
        subprocess.run(["git"] + c, cwd=repo, check=True, env=env)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    spec = {"id": "selftest-bugfix", "type": "bug_fix", "repo": {"url": repo, "commit": commit, "license": "n/a"},
            "instruction": "add() in calc.py returns the wrong result. Fix it. Do not touch other files.",
            "limits": {"max_turns": 12},
            "validators": [{"kind": "tests", "cmd": "python3 -m unittest -q"},
                           {"kind": "diff_check", "allowed": ["calc.py"], "max_files": 1},
                           {"kind": "adherence", "must_change": ["calc.py"],
                            "file_must_not_contain": [{"path": "calc.py", "regex": "a - b"}]}]}
    state = {"mode": "good"}
    srv = HTTPServer(("127.0.0.1", 0), make_handler(state))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    client = harness.Client("http://127.0.0.1:%d/v1" % srv.server_port, "stub")
    out = {}
    for mode in ("good", "noop", "collateral"):
        state["mode"] = mode
        out[mode] = harness.run_task(spec, client, os.path.join(tmp, "root"))
    srv.shutdown()
    g = out["good"]; a = g["accounting"]
    checks = [
        ("good validated", g["validated"]),
        ("good tool counts 2 invalid of 6", (a["tool_calls_attempted"], a["tool_calls_invalid"]) == (6, 2)),
        ("good context growth monotone", a["context_growth"] == sorted(a["context_growth"]) and len(a["context_growth"]) == 7),
        ("good tokens counted", a["output_tokens"] == 70 and a["input_tokens"] > 0),
        ("good energy null without hook", a["energy_joules"] is None),
        ("noop fails tests, still completes", not out["noop"]["validated"] and out["noop"]["accounting"]["completed"]
            and not out["noop"]["validators"][0]["passed"]),
        ("collateral caught by diff_check", not out["collateral"]["validated"]
            and out["collateral"]["validators"][0]["passed"] and not out["collateral"]["validators"][1]["passed"]),
        ("summary rate", harness.summarize(list(out.values()))["validated"] == 1),
    ]
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(("PASS " if ok else "FAIL ") + n)
    print("selftest %s" % ("FAILED: %s" % bad if bad else "OK"))
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
