"""Test 5: tool-call format on long histories. Six OpenAI tool schemas, a history of assistant `tool_calls` and
`tool` messages (large results are real corpus files), then a final request that needs ONE call whose argument was
planted in an early tool result. Sent as chat `messages` + `tools` (the server renders the Inkling template; this
module never writes <|message_*|> text). Score on the parsed `tool_calls`; `finish_reason` is recorded.

The runner must send `tools=case.meta["tools"]` with `case.messages`.
Limit: the server may recover a drifted call (e.g. XML form), so a clean call cannot be told from a recovered one.

Scorers. `strict` (default for v1 and v2 cases, unchanged so old results stay reproducible) compares arguments
exactly (or as a verbatim substring of the source up to 2x). `norm` (default for v3 cases; selectable with
`score(case, response, scorer="norm")`) first applies ONLY these normalizations, each one a convention that a real
tool layer accepts and that the stored failures neither need nor contradict (the failure analysis in
docs/quality-toolcall-v2-analysis.md found 0 format-only failures in 6 x 60 stored replies):
  1. leading/trailing whitespace of string argument values is stripped;
  2. an integer-typed parameter given as an integral float (286.0) is read as the integer (JSON Schema treats 286.0
     as a valid integer).
Deliberately NOT normalized: surrounding quotes or backticks, a trailing slash (a path prefix `src/x/` is not
`src/x`), a leading `./`, case, and everything about wrong values, decoy values, enums, unknown keys, missing
planted keys and the wrong tool. A decoy value is never rescued: the decoy check compares the same normalized
value to the decoy's value."""
from __future__ import annotations
import json
from .. import rng as rngmod
from .common import corpus, make_case
from .needle import PAIRS

NAME = "toolcall"
MAX_TOKENS = 6144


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


def build(ctx: int, seed: int, n: int, counter, variant: str = "v1") -> list:
    """variant v1 = the `full` profile; v2 = multi-argument scenarios (see _one_v2); v3 = v2 with twelve tool
    schemas, more project names and ask wording that uses the nouns of the notes (see _one_v3)."""
    one = {"v1": _one, "v2": _one_v2, "v3": _one_v3}[variant]
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: one(ctx, seed, i, counter, b), MAX_TOKENS)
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


# ------------------------------------------------------------------ variant v2
# Each scenario plants TWO notes for the asked project (the arguments come from different early tool results) and
# near-miss decoy notes of the same two kinds for three other projects (one of them a look-alike name).
def _ids(r) -> tuple[str, str]:
    return f"{r.randint(1000, 9999)}", f"{r.randint(1000, 9999)}"
def _gen_run_tests(r, p):
    tag, _ = _ids(r)
    val = f"tests/{p}_{tag}_gate.py::Gate{tag}"
    verbose = r.choice([True, False])
    return ([f"# RELEASE-GATE: the release gate test target for project {p} is {val}",
             f"# RELEASE-GATE-OUTPUT: project {p} gate runs are made with verbose output set to {str(verbose).lower()}"],
            {"target": val, "verbose": verbose})
def _gen_read_file(r, p):
    tag, _ = _ids(r)
    start = r.randint(10, 400)
    end = start + r.randint(20, 90)
    val = f"docs/runbooks/{p}-{tag}.md"
    return ([f"# RUNBOOK: the on-call runbook for project {p} is stored at {val}",
             f"# RUNBOOK-SECTION: the section of the {p} runbook that matters is lines {start} to {end}"],
            {"path": val, "start_line": start, "end_line": end})
def _gen_get_config(r, p):
    tag, _ = _ids(r)
    key = f"{p}.limits.q{tag}"
    env = r.choice(["dev", "staging", "prod"])
    return ([f"# CONFIG: the rate limit setting for project {p} is the key {key}",
             f"# CONFIG-ENV: the {p} rate limit is read from the {env} environment"], {"key": key, "environment": env})
def _gen_create_ticket(r, p):
    tag, _ = _ids(r)
    sev = r.choice(["low", "medium", "high", "critical"])
    comp = f"{p}-{tag}-svc"
    return ([f"# TRIAGE: incidents for project {p} are filed with severity {sev}",
             f"# OWNER: incidents for project {p} belong to the component {comp}"],
            {"severity": sev, "component": comp})
def _gen_search_code(r, p):
    tag, tag2 = _ids(r)
    sym = f"{p}_retry_{tag}"
    prefix = f"src/{p}_{tag2}/"
    return ([f"# AUDIT: the symbol to search for in project {p} is {sym}",
             f"# AUDIT-SCOPE: the audit of project {p} only covers the path prefix {prefix}"],
            {"query": sym, "path_prefix": prefix})
def _gen_http_request(r, p):
    tag, _ = _ids(r)
    url = f"https://{p}-{tag}.internal.example/api/v1/health"
    method = r.choice(["GET", "POST", "PUT", "DELETE"])
    return ([f"# HEALTH: the health endpoint of project {p} is {url}",
             f"# HEALTH-METHOD: the {p} health endpoint is called with the HTTP method {method}"],
            {"method": method, "url": url})
GEN_V2 = {"run_tests": _gen_run_tests, "read_file": _gen_read_file, "get_config": _gen_get_config,
          "create_ticket": _gen_create_ticket, "search_code": _gen_search_code, "http_request": _gen_http_request}
SCENARIOS_V2 = tuple(GEN_V2)
_ASK_V2 = {
    "run_tests": "Run the release gate test target that was noted earlier for project {p}, with the verbose setting "
                 "that was noted earlier for the same project.",
    "read_file": "Open the on-call runbook that was noted earlier for project {p}, reading only the line range that "
                 "was noted earlier for the same project.",
    "get_config": "Look up the rate limit setting key that was noted earlier for project {p}, in the environment "
                  "that was noted earlier for the same project.",
    "create_ticket": "Open a ticket titled `{title}` for project {p}, with the severity and the component that were "
                     "noted earlier for the same project.",
    "search_code": "Search the code base for the symbol that was noted earlier for project {p}, limited to the path "
                   "prefix that was noted earlier for the same project.",
    "http_request": "Call the health endpoint that was noted earlier for project {p}, with the HTTP method that was "
                    "noted earlier for the same project."}
def _decoy_args(r, scenario: str, project: str, truth: dict, gen=GEN_V2) -> tuple[list, dict]:
    """Notes for another project whose every argument value differs from the asked project's."""
    for _ in range(50):
        notes, args = gen[scenario](r, project)
        if all(args[k] != v for k, v in truth.items()):
            return notes, args
    return notes, args
def _one_v2(ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME + "-v2", ctx, idx)
    scenario = SCENARIOS_V2[idx % len(SCENARIOS_V2)]
    pair = r.choice(PAIRS)
    others = r.sample([q for q in PROJECTS if q not in pair], 2)
    asked, decoy_projects = pair[0], [pair[1]] + others  # first decoy is a look-alike spelling of the asked project
    notes, args = GEN_V2[scenario](r, asked)
    turns = max(8, min(60, budget // 2500))
    early = max(2, turns // 4 + 1)
    planted_turns = sorted(r.sample(range(early), 2))
    extras: dict = {}
    for t, note in zip(planted_turns, notes):
        extras.setdefault(t, []).append(note)
    decoys: dict = {k: [] for k in args}
    for dp in decoy_projects:
        dnotes, dargs = _decoy_args(r, scenario, dp, args)
        for k, v in dargs.items():
            decoys[k].append(v)
        for note in dnotes:
            extras.setdefault(r.randrange(turns), []).append(note)
    per = max(200, (budget - 600) // turns)
    msgs = [{"role": "system", "content": "You are a coding agent with repository tools. Call tools when needed."}]
    source = ""
    for t in range(turns):
        text, used = corpus().filler(counter, per, r)
        path = used[0] if used else "file"
        lines = text.splitlines(keepends=True)
        for note in extras.get(t, []):
            lines.insert(r.randrange(1, max(2, len(lines))), note + "\n")
        text = "".join(lines)
        if t in planted_turns:
            source += text
        cid = f"call_{t:03d}"
        msgs.append({"role": "user", "content": f"Step {t + 1}: open {path} and tell me what it does."})
        msgs.append({"role": "assistant", "content": "", "tool_calls": [{
            "id": cid, "type": "function", "function": {"name": "read_file", "arguments": json.dumps({"path": path})}}]})
        msgs.append({"role": "tool", "tool_call_id": cid, "content": text})
        msgs.append({"role": "assistant", "content": f"Read {path}; it is part of the code base. Ready for the next step."})
    title = f"{asked} check {r.randint(100, 999)}"
    full_args = dict(args)
    if scenario == "create_ticket":
        full_args["title"] = title
        decoys["title"] = []
    ask = _ASK_V2[scenario].format(p=asked, title=title)
    msgs.append({"role": "user", "content": ask + " Make exactly one tool call with the exact values from the "
                 "earlier notes; similarly named projects have different values, so match the project name exactly."})
    truth = {"tool": scenario, "args": full_args, "value": notes[0], "source": source, "decoys": decoys}
    return msgs, truth, {"scenario": scenario, "turns": turns, "tools": TOOLS, "asked_project": asked,
                         "decoy_projects": decoy_projects, "variant": "v2"}
# ------------------------------------------------------------------ variant v3
# v2's design with twelve tool schemas (the six above plus six new ones), 36 project names and, for every scenario,
# note wording that uses the SAME nouns as the ask text (the failure analysis found create_ticket asks saying
# "ticket" against notes saying "incidents"). The new scenarios pick one of 2 to 3 seeded phrasings per note.
TOOLS3 = TOOLS + [
    _fn("deploy_service", "Deploy a service to an environment.",
        {"service": {"type": "string"}, "environment": {"type": "string", "enum": ["dev", "staging", "prod"]},
         "replicas": {"type": "integer"}}, ["service", "environment", "replicas"]),
    _fn("query_metrics", "Query one metric over a time window.",
        {"metric": {"type": "string"}, "window_minutes": {"type": "integer"},
         "aggregation": {"type": "string", "enum": ["avg", "max", "p95", "sum"]}},
        ["metric", "window_minutes", "aggregation"]),
    _fn("set_feature_flag", "Switch one feature flag on or off.",
        {"flag": {"type": "string"}, "enabled": {"type": "boolean"}}, ["flag", "enabled"]),
    _fn("send_notification", "Send a notification to a channel.",
        {"channel": {"type": "string"}, "message": {"type": "string"},
         "priority": {"type": "string", "enum": ["low", "normal", "urgent"]}}, ["channel", "message", "priority"]),
    _fn("list_directory", "List the entries of a directory.",
        {"path": {"type": "string"}, "recursive": {"type": "boolean"}}, ["path", "recursive"]),
    _fn("schedule_job", "Schedule a recurring job.",
        {"name": {"type": "string"}, "cron": {"type": "string"},
         "timezone": {"type": "string", "enum": ["UTC", "Europe/Berlin", "America/New_York", "Asia/Tokyo",
                                                  "Australia/Sydney"]}},
        ["name", "cron", "timezone"]),
]
SCHEMAS3 = {t["function"]["name"]: t["function"]["parameters"] for t in TOOLS3}
PAIRS3 = list(PAIRS) + [("quartz", "quarts"), ("raven", "ravin"), ("sable", "sabel"), ("tundra", "tundre"),
                        ("umber", "umbar"), ("velvet", "velvit"), ("willow", "willoe"), ("xenon", "xenan"),
                        ("yarrow", "yarrou"), ("zephyr", "zefyr"), ("atlas", "atlus"), ("birch", "burch"),
                        ("cedar", "ceder"), ("delta", "delte"), ("falcon", "falkon"), ("glacier", "glasier"),
                        ("hazel", "hazle"), ("iris", "irys"), ("jasper", "jaspar"), ("kestrel", "kestrul")]
PROJECTS3 = [a for a, _ in PAIRS3]
ZONES = ["UTC", "Europe/Berlin", "America/New_York", "Asia/Tokyo", "Australia/Sydney"]
def _gen3_create_ticket(r, p):
    tag, _ = _ids(r)
    sev = r.choice(["low", "medium", "high", "critical"])
    comp = f"{p}-{tag}-svc"
    return ([f"# TRIAGE: tickets for project {p} are filed with severity {sev}",
             f"# OWNER: tickets for project {p} belong to the component {comp}"], {"severity": sev, "component": comp})
def _gen_deploy_service(r, p):
    tag, _ = _ids(r)
    svc = f"{p}-{tag}-api"
    env = r.choice(["dev", "staging", "prod"])
    n = r.randint(2, 12)
    return ([r.choice([f"# DEPLOY: the service to deploy for project {p} is {svc}",
                       f"# DEPLOY: the service that project {p} deploys is {svc}",
                       f"# DEPLOY: for project {p} the service to deploy is named {svc}"]),
             r.choice([f"# DEPLOY-TARGET: the {p} service is deployed to the {env} environment with {n} replicas",
                       f"# DEPLOY-TARGET: project {p} deploys to the {env} environment and runs {n} replicas",
                       f"# DEPLOY-TARGET: the environment for the {p} deployment is {env}, the replicas are {n}"])],
            {"service": svc, "environment": env, "replicas": n})
def _gen_query_metrics(r, p):
    tag, _ = _ids(r)
    metric = f"{p}.latency.m{tag}"
    window = r.choice([5, 15, 30, 60, 120, 240, 720])
    agg = r.choice(["avg", "max", "p95", "sum"])
    return ([r.choice([f"# METRIC: the metric to query for project {p} is {metric}",
                       f"# METRIC: the metric that project {p} queries is named {metric}"]),
             r.choice([f"# METRIC-WINDOW: the {p} metric is queried over a window of {window} minutes with the "
                       f"{agg} aggregation",
                       f"# METRIC-WINDOW: project {p} metric queries use a window of {window} minutes and the "
                       f"{agg} aggregation"])],
            {"metric": metric, "window_minutes": window, "aggregation": agg})
def _gen_set_feature_flag(r, p):
    tag, _ = _ids(r)
    flag = f"{p}_beta_{tag}"
    on = r.choice([True, False])
    return ([r.choice([f"# FLAG: the feature flag to change for project {p} is {flag}",
                       f"# FLAG: project {p} changes the feature flag {flag}"]),
             r.choice([f"# FLAG-STATE: the {p} feature flag is to be set with enabled {str(on).lower()}",
                       f"# FLAG-STATE: for project {p} the enabled value of the feature flag is {str(on).lower()}"])],
            {"flag": flag, "enabled": on})
def _gen_send_notification(r, p):
    tag, _ = _ids(r)
    chan = f"#{p}-ops-{tag}"
    prio = r.choice(["low", "normal", "urgent"])
    return ([r.choice([f"# NOTIFY: the notification channel for project {p} is {chan}",
                       f"# NOTIFY: project {p} sends its notification to the channel {chan}"]),
             r.choice([f"# NOTIFY-PRIORITY: notifications for project {p} are sent with the priority {prio}",
                       f"# NOTIFY-PRIORITY: the {p} notification priority is {prio}"])],
            {"channel": chan, "priority": prio})
def _gen_list_directory(r, p):
    tag, _ = _ids(r)
    path = f"services/{p}_{tag}/"
    rec = r.choice([True, False])
    return ([r.choice([f"# LAYOUT: the directory to list for project {p} is {path}",
                       f"# LAYOUT: project {p} lists the directory {path}"]),
             r.choice([f"# LAYOUT-RECURSION: the {p} directory listing has the recursive setting {str(rec).lower()}",
                       f"# LAYOUT-RECURSION: for project {p} the recursive value of the directory listing is "
                       f"{str(rec).lower()}"])],
            {"path": path, "recursive": rec})
def _gen_schedule_job(r, p):
    tag, _ = _ids(r)
    name = f"{p}-sync-{tag}"
    cron = f"{r.choice([0, 15, 30, 45])} {r.randint(0, 23)} * * {r.randint(1, 7)}"
    zone = r.choice(ZONES)
    return ([r.choice([f"# JOB: the job to schedule for project {p} is named {name}",
                       f"# JOB: project {p} schedules the job named {name}"]),
             r.choice([f"# JOB-SCHEDULE: the {p} job runs with the cron expression {cron} in the time zone {zone}",
                       f"# JOB-SCHEDULE: for project {p} the cron expression is {cron} and the time zone is {zone}"])],
            {"name": name, "cron": cron, "timezone": zone})
GEN_V3 = dict(GEN_V2, create_ticket=_gen3_create_ticket, deploy_service=_gen_deploy_service,
              query_metrics=_gen_query_metrics, set_feature_flag=_gen_set_feature_flag,
              send_notification=_gen_send_notification, list_directory=_gen_list_directory,
              schedule_job=_gen_schedule_job)
SCENARIOS_V3 = tuple(GEN_V3)
_ASK_V3 = dict(_ASK_V2, **{
    "create_ticket": "Open a ticket titled `{title}` for project {p}, with the severity and the component that were "
                     "noted earlier for tickets of the same project.",
    "deploy_service": "Deploy the service that was noted earlier for project {p}, to the environment and with the "
                      "replicas that were noted earlier for the same project.",
    "query_metrics": "Query the metric that was noted earlier for project {p}, with the window in minutes and the "
                     "aggregation that were noted earlier for the same project.",
    "set_feature_flag": "Set the feature flag that was noted earlier for project {p}, with the enabled value that "
                        "was noted earlier for the same project.",
    "send_notification": "Send a notification with the message `{title}` to the channel that was noted earlier for "
                         "project {p}, with the priority that was noted earlier for the same project.",
    "list_directory": "List the directory that was noted earlier for project {p}, with the recursive setting that "
                      "was noted earlier for the same project.",
    "schedule_job": "Schedule the job that was noted earlier for project {p}, with the cron expression and the time "
                    "zone that were noted earlier for the same project."})
_TITLE_ARG = {"create_ticket": "title", "send_notification": "message"}  # args given in the ask, not in the notes
def _one_v3(ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME + "-v3", ctx, idx)
    scenario = SCENARIOS_V3[idx % len(SCENARIOS_V3)]
    pair = r.choice(PAIRS3)
    others = r.sample([q for q in PROJECTS3 if q not in pair], 2)
    asked, decoy_projects = pair[0], [pair[1]] + others  # first decoy is a look-alike spelling of the asked project
    notes, args = GEN_V3[scenario](r, asked)
    turns = max(8, min(60, budget // 2500))
    early = max(2, turns // 4 + 1)
    planted_turns = sorted(r.sample(range(early), 2))
    extras: dict = {}
    for t, note in zip(planted_turns, notes):
        extras.setdefault(t, []).append(note)
    decoys: dict = {k: [] for k in args}
    for dp in decoy_projects:
        dnotes, dargs = _decoy_args(r, scenario, dp, args, GEN_V3)
        for k, v in dargs.items():
            decoys[k].append(v)
        for note in dnotes:
            extras.setdefault(r.randrange(turns), []).append(note)
    per = max(200, (budget - 600) // turns)
    msgs = [{"role": "system", "content": "You are a coding agent with repository tools. Call tools when needed."}]
    source = ""
    for t in range(turns):
        text, used = corpus().filler(counter, per, r)
        path = used[0] if used else "file"
        lines = text.splitlines(keepends=True)
        for note in extras.get(t, []):
            lines.insert(r.randrange(1, max(2, len(lines))), note + "\n")
        text = "".join(lines)
        if t in planted_turns:
            source += text
        cid = f"call_{t:03d}"
        msgs.append({"role": "user", "content": f"Step {t + 1}: open {path} and tell me what it does."})
        msgs.append({"role": "assistant", "content": "", "tool_calls": [{
            "id": cid, "type": "function", "function": {"name": "read_file", "arguments": json.dumps({"path": path})}}]})
        msgs.append({"role": "tool", "tool_call_id": cid, "content": text})
        msgs.append({"role": "assistant", "content": f"Read {path}; it is part of the code base. Ready for the next step."})
    title = f"{asked} check {r.randint(100, 999)}"
    full_args = dict(args)
    if scenario in _TITLE_ARG:
        full_args[_TITLE_ARG[scenario]] = title
        decoys[_TITLE_ARG[scenario]] = []
    ask = _ASK_V3[scenario].format(p=asked, title=title)
    msgs.append({"role": "user", "content": ask + " Make exactly one tool call with the exact values from the "
                 "earlier notes; similarly named projects have different values, so match the project name exactly."})
    truth = {"tool": scenario, "args": full_args, "value": notes[0], "source": source, "decoys": decoys}
    return msgs, truth, {"scenario": scenario, "turns": turns, "tools": TOOLS3, "asked_project": asked,
                         "decoy_projects": decoy_projects, "variant": "v3"}
def _tool_calls(response) -> list:
    if isinstance(response, dict):
        return response.get("tool_calls") or []
    return []


def _check_schema(name: str, args, schemas=None) -> bool:
    """Required keys present, no unknown keys, types and enums valid."""
    sch = (schemas or SCHEMAS)[name]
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


def _norm_value(got, prop: dict):
    if isinstance(got, str):
        return got.strip()
    if prop.get("type") == "integer" and isinstance(got, float) and got.is_integer():
        return int(got)
    return got
def _norm_args(name: str, args, schemas=None):
    if not isinstance(args, dict):
        return args
    props = (schemas or SCHEMAS)[name]["properties"]
    return {k: _norm_value(v, props[k]) if k in props else v for k, v in args.items()}
def _arg_ok_norm(got, want, source: str, schema_prop: dict) -> bool:
    return _arg_ok(_norm_value(got, schema_prop), want, source)
def _v2_metrics(case, name, args, m: dict) -> None:
    """v2 only: tool_ok, one arg_<name> flag per planted argument and decoy_arg (an argument equals the value that
    a decoy project's note gave for the same argument)."""
    t = case.truth
    m["tool_ok"] = name == t["tool"]
    got = args if isinstance(args, dict) and m["tool_ok"] else {}
    for k, v in t["args"].items():
        m[f"arg_{k}"] = bool(m["tool_ok"] and k in got and _arg_ok(got[k], v, t["source"]))
    m["decoy_arg"] = any(k in got and any(type(got[k]) is type(d) and got[k] == d for d in ds)
                         for k, ds in t["decoys"].items())
def score(case, response, scorer: str | None = None) -> dict:
    """scorer None: `strict` for v1/v2 cases, `norm` for v3 cases (see the module docstring)."""
    scorer = scorer or ("norm" if case.meta.get("variant") == "v3" else "strict")
    if scorer not in ("strict", "norm"):
        raise ValueError(f"unknown scorer {scorer!r}")
    return _score(case, response, scorer == "norm")
def _score(case, response, norm: bool) -> dict:
    schemas = SCHEMAS3 if case.meta.get("variant") == "v3" else SCHEMAS
    calls = _tool_calls(response)
    finish = response.get("finish_reason") if isinstance(response, dict) else None
    m = {"finish_reason": finish, "n_calls": len(calls), "name_ok": False, "json_ok": False, "schema_ok": False,
         "args_ok": False}
    if "decoys" in case.truth:
        m.update({"tool_ok": False, "decoy_arg": False, **{f"arg_{k}": False for k in case.truth["args"]}})
    ok = 0.0
    if len(calls) == 1 and isinstance(calls[0], dict):
        fn = calls[0].get("function") or {}
        name, raw = fn.get("name"), fn.get("arguments")
        m["name_ok"] = name in schemas
        try:
            args = json.loads(raw) if isinstance(raw, str) else raw
            m["json_ok"] = isinstance(args, dict)
        except (TypeError, ValueError):
            args = None
        if norm and m["name_ok"] and m["json_ok"]:
            args = _norm_args(name, args, schemas)
        if m["name_ok"] and m["json_ok"]:
            m["schema_ok"] = _check_schema(name, args, schemas)
        if m["schema_ok"] and name == case.truth["tool"]:
            m["args_ok"] = all(_arg_ok(args.get(k), v, case.truth["source"]) for k, v in case.truth["args"].items())
        ok = 1.0 if m["name_ok"] and m["schema_ok"] and m["args_ok"] else 0.0
        if "decoys" in case.truth:
            _v2_metrics(case, name, args, m)
    if norm:
        m["scorer"] = "norm"
    return {"items": [{"item_id": case.case_id, "score": ok, "metrics": m}]}


def oracle(case) -> dict:
    t = case.truth
    return {"content": None, "tool_calls": [{"id": "call_oracle", "type": "function",
                                              "function": {"name": t["tool"], "arguments": json.dumps(t["args"])}}],
            "finish_reason": "tool_calls"}
