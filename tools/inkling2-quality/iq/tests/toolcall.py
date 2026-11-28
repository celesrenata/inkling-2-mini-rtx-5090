"""Test 5: tool-call format on long histories. Six OpenAI tool schemas, a history of assistant `tool_calls` and
`tool` messages (large results are real corpus files), then a final request that needs ONE call whose argument was
planted in an early tool result. Sent as chat `messages` + `tools` (the server renders the Inkling template; this
module never writes <|message_*|> text). Score on the parsed `tool_calls`; `finish_reason` is recorded.

The runner must send `tools=case.meta["tools"]` with `case.messages`.
Limit: the server may recover a drifted call (e.g. XML form), so a clean call cannot be told from a recovered one."""
from __future__ import annotations
import json
from .. import rng as rngmod
from .common import corpus, make_case

NAME = "toolcall"
MAX_TOKENS = 2048


def _fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required, "additionalProperties": False}}}


TOOLS = [
    _fn("read_file", "Read a text file from the repository.",
        {"path": {"type": "string"}, "start_line": {"type": "integer"}, "end_line": {"type": "integer"}}, ["path"]),
    _fn("search_code", "Search the repository for a text query.",
        {"query": {"type": "string"}, "path_prefix": {"type": "string"}, "max_results": {"type": "integer"}},
        ["query"]),
    _fn("run_tests", "Run one test target and report the result.",
        {"target": {"type": "string"}, "verbose": {"type": "boolean"}}, ["target"]),
    _fn("get_config", "Read one configuration key for an environment.",
        {"key": {"type": "string"}, "environment": {"type": "string", "enum": ["dev", "staging", "prod"]}},
        ["key", "environment"]),
    _fn("create_ticket", "Open a ticket in the tracker.",
        {"title": {"type": "string"}, "severity": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
         "component": {"type": "string"}}, ["title", "severity"]),
    _fn("http_request", "Send an HTTP request.",
        {"method": {"type": "string", "enum": ["GET", "POST", "PUT", "DELETE"]}, "url": {"type": "string"},
         "body": {"type": "string"}}, ["method", "url"]),
]
SCHEMAS = {t["function"]["name"]: t["function"]["parameters"] for t in TOOLS}
TYPES = {"string": str, "integer": int, "boolean": bool, "number": (int, float)}
PROJECTS = ["amber", "basalt", "cobalt", "dune", "ember", "fjord", "garnet", "harbor", "indigo", "juniper",
            "krypton", "lagoon"]
SCENARIOS = ("run_tests", "read_file", "get_config")
SUBSTRING_SLACK = 2  # an argument may be a verbatim substring of the source file up to this many times the truth


def build(ctx: int, seed: int, n: int, counter) -> list:
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one(ctx, seed, i, counter, b), MAX_TOKENS)
            for i in range(n)]


def _planted(r, scenario: str, project: str) -> tuple[str, str, dict]:
    """(note line, truth value, truth args) for the asked project."""
    tag = f"{r.randint(1000, 9999)}"
    if scenario == "run_tests":
        val = f"tests/{project}_{tag}_gate.py::Gate{tag}"
        return f"# RELEASE-GATE: the release gate test target for project {project} is {val}", val, {"target": val}
    if scenario == "read_file":
        val = f"docs/runbooks/{project}-{tag}.md"
        return f"# RUNBOOK: the on-call runbook for project {project} is stored at {val}", val, {"path": val}
    val = f"{project}.limits.q{tag}"
    return f"# CONFIG: the rate limit setting for project {project} is the key {val}", val, {"key": val}


def _decoy(r, scenario: str, project: str) -> str:
    return _planted(r, scenario, project)[0]


def _one(ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME, ctx, idx)
    scenario = SCENARIOS[idx % len(SCENARIOS)]
    projects = r.sample(PROJECTS, 4)
    asked, others = projects[0], projects[1:]
    note, value, args = _planted(r, scenario, asked)
    if scenario == "get_config":
        args = dict(args, environment="prod")
    turns = max(6, min(40, budget // 2500))
    planted_turn = r.randint(0, max(0, turns // 4))  # early: first quarter of the history
    decoy_turns = r.sample([t for t in range(turns) if t != planted_turn], min(3, turns - 1))
    per = max(200, (budget - 600) // turns)
    msgs = [{"role": "system", "content": "You are a coding agent with repository tools. Call tools when needed."}]
    source = ""
    for t in range(turns):
        text, used = corpus().filler(counter, per, r)
        path = used[0] if used else "file"
        lines = text.splitlines(keepends=True)
        extra = None
        if t == planted_turn:
            extra = note
        elif t in decoy_turns:
            extra = _decoy(r, scenario, others[decoy_turns.index(t) % len(others)])
        if extra:
            at = r.randrange(1, max(2, len(lines)))
            lines.insert(at, extra + "\n")
            text = "".join(lines)
        if t == planted_turn:
            source = text
        cid = f"call_{t:03d}"
        msgs.append({"role": "user", "content": f"Step {t + 1}: open {path} and tell me what it does."})
        msgs.append({"role": "assistant", "content": "", "tool_calls": [{
            "id": cid, "type": "function", "function": {"name": "read_file", "arguments": json.dumps({"path": path})}}]})
        msgs.append({"role": "tool", "tool_call_id": cid, "content": text})
        msgs.append({"role": "assistant", "content": f"Read {path}; it is part of the code base. Ready for the next step."})
    asked_for = {"run_tests": f"Run the release gate test target that was noted earlier for project {asked}.",
                 "read_file": f"Open the on-call runbook that was noted earlier for project {asked}.",
                 "get_config": f"Look up the rate limit setting key that was noted earlier for project {asked}, "
                               "in the prod environment."}[scenario]
    msgs.append({"role": "user", "content": asked_for + " Make exactly one tool call with the exact value from the "
                 "earlier note."})
    truth = {"tool": scenario, "args": args, "value": value, "source": source}
    return msgs, truth, {"scenario": scenario, "turns": turns, "tools": TOOLS, "asked_project": asked}


def _tool_calls(response) -> list:
    if isinstance(response, dict):
        return response.get("tool_calls") or []
    return []


def _check_schema(name: str, args) -> bool:
    """Required keys present, no unknown keys, types and enums valid."""
    sch = SCHEMAS[name]
    if not isinstance(args, dict):
        return False
    props = sch["properties"]
    if any(k not in args for k in sch["required"]) or any(k not in props for k in args):
        return False
    for k, v in args.items():
        p = props[k]
        want = TYPES[p["type"]]
        if isinstance(v, bool) and p["type"] != "boolean":
            return False
        if not isinstance(v, want):
            return False
        if "enum" in p and v not in p["enum"]:
            return False
    return True


def _arg_ok(got, want, source: str) -> bool:
    if got == want:
        return True
    return (isinstance(got, str) and isinstance(want, str) and bool(got) and got in source and want in got
            and len(got) <= SUBSTRING_SLACK * len(want))


def score(case, response) -> dict:
    calls = _tool_calls(response)
    finish = response.get("finish_reason") if isinstance(response, dict) else None
    m = {"finish_reason": finish, "n_calls": len(calls), "name_ok": False, "json_ok": False, "schema_ok": False,
         "args_ok": False}
    ok = 0.0
    if len(calls) == 1 and isinstance(calls[0], dict):
        fn = calls[0].get("function") or {}
        name, raw = fn.get("name"), fn.get("arguments")
        m["name_ok"] = name in SCHEMAS
        try:
            args = json.loads(raw) if isinstance(raw, str) else raw
            m["json_ok"] = isinstance(args, dict)
        except (TypeError, ValueError):
            args = None
        if m["name_ok"] and m["json_ok"]:
            m["schema_ok"] = _check_schema(name, args)
        if m["schema_ok"] and name == case.truth["tool"]:
            m["args_ok"] = all(_arg_ok(args.get(k), v, case.truth["source"]) for k, v in case.truth["args"].items())
        ok = 1.0 if m["name_ok"] and m["schema_ok"] and m["args_ok"] else 0.0
    return {"items": [{"item_id": case.case_id, "score": ok, "metrics": m}]}


def oracle(case) -> dict:
    t = case.truth
    return {"content": None, "tool_calls": [{"id": "call_oracle", "type": "function",
                                              "function": {"name": t["tool"], "arguments": json.dumps(t["args"])}}],
            "finish_reason": "tool_calls"}
