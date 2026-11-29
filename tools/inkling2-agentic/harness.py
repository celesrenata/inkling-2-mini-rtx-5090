#!/usr/bin/env python3
"""Inkling-2 agentic evaluation harness (stdlib only).

Runs a tool-calling agent (OpenAI chat-completions protocol, any endpoint)
against a task in a disposable git worktree, then scores it with deterministic
validators only. No LLM judge. Nothing here fabricates numbers: fields that
cannot be measured are null.
"""
import argparse, fnmatch, hashlib, json, os, re, shutil, subprocess, sys
import tempfile, time, urllib.request, urllib.error

TOOLS = [
    {"type": "function", "function": {"name": "list_dir", "description": "List a directory relative to the repo root.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read a text file.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Create or overwrite a file.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                       "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "run_cmd", "description": "Run a shell command in the repo root.",
        "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
]
OUTPUT_CAP = 8000


def sh(cmd, cwd, timeout=300, env=None):
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str), cwd=cwd, capture_output=True, text=True,
                           timeout=timeout, env=env)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, "timeout after %ss" % timeout


def git(args, cwd, timeout=600):
    return sh(["git"] + args, cwd, timeout)


# ---------------------------------------------------------------- workspace
class Workspace:
    """Disposable detached git worktree of repo@commit, optionally run in docker."""

    def __init__(self, spec, root, sandbox="none", docker_image="python:3.12-slim"):
        self.spec, self.sandbox, self.image = spec, sandbox, docker_image
        self.root = root
        url, commit = spec["repo"]["url"], spec["repo"]["commit"]
        key = hashlib.sha1(url.encode()).hexdigest()[:12]
        self.cache = os.path.join(root, "cache", key)
        if not os.path.isdir(self.cache):
            os.makedirs(os.path.dirname(self.cache), exist_ok=True)
            rc, out = git(["clone", "--quiet", "--no-checkout", url, self.cache], root)
            if rc:
                raise RuntimeError("clone failed: " + out)
        rc, _ = git(["cat-file", "-e", commit + "^{commit}"], self.cache)
        if rc:
            rc, out = git(["fetch", "--quiet", "origin", commit], self.cache)
            if rc:
                raise RuntimeError("commit %s unavailable: %s" % (commit, out))
        self.dir = os.path.join(root, "work", "%s-%d" % (spec["id"], int(time.time() * 1000)))
        os.makedirs(os.path.dirname(self.dir), exist_ok=True)
        rc, out = git(["worktree", "add", "--detach", self.dir, commit], self.cache)
        if rc:
            raise RuntimeError("worktree add failed: " + out)
        self.base = commit
        for c in spec.get("setup_cmds", []):
            rc, out = self.run(c, timeout=spec.get("setup_timeout", 900))
            if rc:
                raise RuntimeError("setup failed (%s): %s" % (c, out[-500:]))

    def run(self, cmd, timeout=300):
        if self.sandbox == "docker":
            return sh(["docker", "run", "--rm", "-v", self.dir + ":/w", "-w", "/w", self.image, "sh", "-c", cmd],
                      self.dir, timeout)
        return sh(cmd, self.dir, timeout)

    def safe(self, rel):
        p = os.path.realpath(os.path.join(self.dir, rel))
        if p != os.path.realpath(self.dir) and not p.startswith(os.path.realpath(self.dir) + os.sep):
            raise ValueError("path escapes repo: " + rel)
        return p

    def changed_files(self):
        _, out = git(["status", "--porcelain", "--untracked-files=all"], self.dir)
        files = []
        for line in out.splitlines():
            f = line[3:].split(" -> ")[-1].strip().strip('"')
            parts = f.split("/")
            if not ("__pycache__" in parts or f.endswith(".pyc") or parts[0] == ".venv"
                    or any(x.endswith(".egg-info") for x in parts)):  # bytecode and setup artifacts
                files.append(f)
        return sorted(set(files))

    def cleanup(self):
        git(["worktree", "remove", "--force", self.dir], self.cache)
        shutil.rmtree(self.dir, ignore_errors=True)


# ---------------------------------------------------------------- tool exec
def exec_tool(ws, name, args, timeout):
    """Returns (status, text). status: ok | invalid | error."""
    try:
        if name == "list_dir":
            p = ws.safe(args["path"])
            return "ok", "\n".join(sorted(os.listdir(p)))
        if name == "read_file":
            with open(ws.safe(args["path"]), errors="replace") as f:
                return "ok", f.read()[:OUTPUT_CAP * 4]
        if name == "write_file":
            p = ws.safe(args["path"])
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(args["content"])
            return "ok", "wrote %d bytes" % len(args["content"])
        if name == "run_cmd":
            rc, out = ws.run(args["cmd"], timeout)
            return "ok", "exit=%d\n%s" % (rc, out[-OUTPUT_CAP:])
    except (KeyError, TypeError) as e:
        return "invalid", "bad arguments: %r" % e
    except (OSError, ValueError) as e:
        return "error", str(e)
    return "invalid", "unknown tool: " + str(name)


# ---------------------------------------------------------------- model client
class Client:
    def __init__(self, endpoint, model, api_key=None, retries=2, timeout=600):
        self.url = endpoint.rstrip("/") + "/chat/completions"
        self.model, self.key, self.retries, self.timeout = model, api_key, retries, timeout

    def chat(self, messages, max_tokens):
        body = json.dumps({"model": self.model, "messages": messages, "tools": TOOLS, "tool_choice": "auto",
                           "temperature": 0, "max_tokens": max_tokens}).encode()
        h = {"Content-Type": "application/json"}
        if self.key:
            h["Authorization"] = "Bearer " + self.key
        retries = 0
        while True:
            t0 = time.time()
            try:
                req = urllib.request.Request(self.url, body, h)
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.load(r), time.time() - t0, retries
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ConnectionError):
                retries += 1
                if retries > self.retries:
                    raise
                time.sleep(min(2 ** retries, 10))


def energy_joules():
    """Energy hook: INKLING_ENERGY_CMD must print cumulative joules (float). Else None."""
    cmd = os.environ.get("INKLING_ENERGY_CMD")
    if not cmd:
        return None
    rc, out = sh(cmd, None, 30)
    try:
        return float(out.strip().split()[0]) if rc == 0 else None
    except (ValueError, IndexError):
        return None


# ---------------------------------------------------------------- agent loop
def run_agent(ws, spec, client):
    lim = spec.get("limits", {})
    max_turns, max_tokens = lim.get("max_turns", 30), lim.get("max_tokens_per_turn", 4096)
    msgs = [{"role": "system", "content": "You are a software engineer working in a git repository. Use the tools "
             "to complete the task. When finished, reply with a short final message and no tool calls."},
            {"role": "user", "content": spec["instruction"]}]
    a = dict(input_tokens=0, output_tokens=0, tool_calls_attempted=0, tool_calls_executed=0, tool_calls_invalid=0,
             retries=0, turns=0, context_growth=[], gpu_busy_s=0.0, completed=False, stop_reason="max_turns",
             final_message="")
    e0, t0 = energy_joules(), time.time()
    for _ in range(max_turns):
        try:
            resp, dt, rt = client.chat(msgs, max_tokens)
        except Exception as e:
            a["stop_reason"] = "endpoint_error: %s" % e
            break
        a["turns"] += 1
        a["retries"] += rt
        a["gpu_busy_s"] += dt  # wall-clock of requests: occupancy proxy, not measured GPU utilisation
        u = resp.get("usage") or {}
        a["input_tokens"] += u.get("prompt_tokens", 0)
        a["output_tokens"] += u.get("completion_tokens", 0)
        a["context_growth"].append(u.get("prompt_tokens"))
        m = resp["choices"][0]["message"]
        msgs.append({k: v for k, v in m.items() if v is not None})
        calls = m.get("tool_calls") or []
        if not calls:
            a["completed"], a["stop_reason"], a["final_message"] = True, "agent_finished", m.get("content") or ""
            break
        for c in calls:
            a["tool_calls_attempted"] += 1
            fn = c.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
                if not isinstance(args, dict):
                    raise ValueError
            except ValueError:
                args, status, text = {}, "invalid", "arguments are not a JSON object"
            else:
                status, text = exec_tool(ws, fn.get("name"), args, lim.get("cmd_timeout", 300))
            if status == "invalid":
                a["tool_calls_invalid"] += 1
            else:
                a["tool_calls_executed"] += 1
            msgs.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": text[:OUTPUT_CAP]})
    a["elapsed_s"] = time.time() - t0
    e1 = energy_joules()
    a["energy_joules"] = (e1 - e0) if (e0 is not None and e1 is not None) else None
    return a


# ---------------------------------------------------------------- validators
def run_validators(ws, spec):
    results = []
    changed = ws.changed_files()
    for v in spec["validators"]:
        k, name = v["kind"], v.get("name", v["kind"])
        if k in ("tests", "build", "static", "regression"):
            rc, out = ws.run(v["cmd"], v.get("timeout", 600))
            ok = rc == v.get("expect_exit", 0)
            if ok and v.get("must_match") and not re.search(v["must_match"], out):
                ok = False
            results.append(dict(name=name, kind=k, passed=ok, detail=out[-400:]))
        elif k == "diff_check":  # unintended-modification check
            allowed = v.get("allowed", ["*"])
            bad = [f for f in changed if not any(fnmatch.fnmatch(f, g) for g in allowed)
                   or any(fnmatch.fnmatch(f, g) for g in v.get("forbidden", []))]
            ok = not bad and len(changed) <= v.get("max_files", 10 ** 6)
            results.append(dict(name=name, kind=k, passed=ok, detail="changed=%s unexpected=%s" % (changed, bad)))
        elif k == "adherence":  # deterministic instruction-adherence checks
            probs = []
            for f in v.get("must_change", []):
                if f not in changed:
                    probs.append("not changed: " + f)
            for r in v.get("file_must_contain", []):
                p = os.path.join(ws.dir, r["path"])
                txt = open(p, errors="replace").read() if os.path.isfile(p) else ""
                if not re.search(r["regex"], txt):
                    probs.append("%s missing /%s/" % (r["path"], r["regex"]))
            for r in v.get("file_must_not_contain", []):
                p = os.path.join(ws.dir, r["path"])
                if os.path.isfile(p) and re.search(r["regex"], open(p, errors="replace").read()):
                    probs.append("%s contains /%s/" % (r["path"], r["regex"]))
            results.append(dict(name=name, kind=k, passed=not probs, detail="; ".join(probs)))
        else:
            results.append(dict(name=name, kind=k, passed=False, detail="unknown validator kind"))
    return results


def run_task(spec, client, root, sandbox="none", keep=False):
    ws = Workspace(spec, root, sandbox)
    try:
        acct = run_agent(ws, spec, client)
        vals = run_validators(ws, spec)
        validated = all(v["passed"] for v in vals) and acct["completed"]
        acct["gpu_hours"] = acct["gpu_busy_s"] / 3600.0
        return dict(task=spec["id"], type=spec["type"], commit=spec["repo"]["commit"], validated=validated,
                    validators=vals, accounting=acct, diff=git(["diff", "HEAD"], ws.dir)[1][:20000])
    finally:
        if not keep:
            ws.cleanup()


def summarize(results):
    n = len(results)
    ok = sum(r["validated"] for r in results)
    gh = sum(r["accounting"]["gpu_hours"] for r in results)
    ej = [r["accounting"]["energy_joules"] for r in results]
    s = dict(tasks=n, validated=ok, completion_rate=(sum(r["accounting"]["completed"] for r in results) / n) if n else None,
             gpu_hours_occupancy_proxy=gh, validated_per_gpu_hour=(ok / gh) if gh else None,
             energy_joules=None if any(e is None for e in ej) else sum(ej))
    for f in ("input_tokens", "output_tokens", "tool_calls_attempted", "tool_calls_executed", "tool_calls_invalid",
              "retries", "elapsed_s"):
        s[f] = sum(r["accounting"][f] for r in results)
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tasks", nargs="+", help="task spec JSON file(s)")
    ap.add_argument("--endpoint", required=True, help="OpenAI-compatible base URL, e.g. http://host:8000/v1")
    ap.add_argument("--model", default="default")
    ap.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY"))
    ap.add_argument("--workroot", default=os.path.join(tempfile.gettempdir(), "inkling2-agentic"))
    ap.add_argument("--sandbox", choices=["none", "docker"], default="docker",
                    help="docker (default) isolates run_cmd; none runs model-driven shell on the HOST")
    ap.add_argument("--task", action="append", default=[], help="with a bundle file, run only this task id (repeatable)")
    ap.add_argument("--out", default="-")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args(argv)
    client = Client(a.endpoint, a.model, a.api_key)
    results = []
    for t in a.tasks:
        with open(t) as f:
            spec = json.load(f)
        specs = spec["tasks"] if isinstance(spec, dict) and "tasks" in spec else [spec]
        for sp in specs:
            if a.task and sp.get("id") not in a.task:
                continue
            results.append(run_task(sp, client, a.workroot, a.sandbox, a.keep))
    doc = json.dumps(dict(summary=summarize(results), results=results), indent=2)
    if a.out == "-":
        print(doc)
    else:
        open(a.out, "w").write(doc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
