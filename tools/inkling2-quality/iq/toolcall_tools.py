"""Toolcall v2 diagnosis tools (CPU only; nothing here starts an engine or touches a GPU).

  dump     rebuild the 60 toolcall v2 cases with the EXACT tokenizer (host), check every prompt hash against the
           stored results and write the compact truth (toolcall-truth.json) so the rest runs offline
  analyze  classify every failing toolcall item of the stored runs, audit the items for ambiguity, write
           failure-analysis.json / .md
  rescore  re-score the stored toolcall answers with the normalizing scorer and write rescored results.json files
"""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from types import SimpleNamespace

RUNS = ("fp8", "fp8-rerun", "k8v4", "nvfp4-f6", "pre-f16", "pre-fp8")
NOTE_RE = re.compile(r"^# (RELEASE-GATE-OUTPUT|RELEASE-GATE|RUNBOOK-SECTION|RUNBOOK|CONFIG-ENV|CONFIG|TRIAGE|OWNER|"
                     r"AUDIT-SCOPE|AUDIT|HEALTH-METHOD|HEALTH): (.*)$")
REFUSAL_RE = re.compile(r"not (been )?(noted|recorded|mentioned|specified|provided|stated|found)|no [\w\s]{0,40}"
                        r"(was|were|has been|have been) (noted|recorded|mentioned|specified)|was ?n.t (noted|"
                        r"mentioned)|no [\w ]{0,30}(noted|mentioned)|cannot find|can.t find|could not find|"
                        r"not available|unable to find|does not (say|specify|mention)", re.I)


def _load(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def _toolcall_items(res: dict) -> dict:
    return {i["item_id"]: i for i in res["items"] if i["test"] == "toolcall"}


# ------------------------------------------------------------------ dump
def prompt_facts(case) -> dict:
    """Facts about the planted notes computed from the prompt messages (not from the builder's internals)."""
    asked = case.meta["asked_project"]
    notes = []
    for ti, m in enumerate(x for x in case.messages if x["role"] == "tool"):
        for ln in m["content"].splitlines():
            g = NOTE_RE.match(ln)
            if g:
                notes.append({"turn": ti, "kind": g.group(1), "text": ln,
                              "asked": bool(re.search(rf"\b{re.escape(asked)}\b", ln))})
    return {"notes": notes, "asked_notes": sum(1 for n in notes if n["asked"]),
            "asked_kinds": sorted(n["kind"] for n in notes if n["asked"]),
            "final_user": case.messages[-1]["content"]}


def dump_truth(basalt_root: str, model: str, seed: int, results_dir: str, out: str) -> int:
    from .tests import toolcall
    from .tokens import TokenCounter
    counter = TokenCounter.exact(basalt_root, model)
    stored = {r: _toolcall_items(_load(os.path.join(results_dir, r, "results.json")))
              for r in RUNS if os.path.exists(os.path.join(results_dir, r, "results.json"))}
    if not stored:
        print(f"no results found under {results_dir}", file=sys.stderr)
        return 2
    items = {}
    for ctx in (32768, 131072):
        for c in toolcall.build(ctx, seed, 30, counter, variant="v2"):
            items[c.case_id] = {"ctx": c.ctx, "prompt_hash": c.prompt_hash, "actual_tokens": c.actual_tokens,
                                "truth": c.truth,
                                "meta": {k: v for k, v in c.meta.items() if k != "tools"},
                                "facts": prompt_facts(c)}
    bad = 0
    for r, st in stored.items():
        ok = sum(1 for k, v in st.items() if k in items and items[k]["prompt_hash"] == v["prompt_hash"])
        print(f"{r}: {ok} of {len(st)} prompt hashes match")
        bad += len(st) - ok
    if bad or len(items) != 60:
        print(f"MISMATCH: {bad} stored hashes differ, {len(items)} cases built", file=sys.stderr)
        return 1
    with open(out, "w") as f:
        json.dump({"schema": 1, "seed": seed, "variant": "v2", "tokens": counter.info(), "items": items}, f, indent=0)
    print(f"wrote {out}: {len(items)} items")
    return 0


# ------------------------------------------------------------------ analyze
def parse_answer(item: dict) -> tuple[list | None, str]:
    """(tool_calls list or None, text). A stored answer is the tool_calls JSON, or the reply text when it had content."""
    a = item.get("answer") or ""
    try:
        v = json.loads(a)
        if isinstance(v, list) and all(isinstance(x, dict) and "function" in x for x in v):
            return v, ""
    except ValueError:
        pass
    return None, a


def _call_args(calls: list | None):
    if not calls or len(calls) != 1:
        return None, None
    fn = calls[0].get("function") or {}
    raw = fn.get("arguments")
    try:
        args = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        args = None
    return fn.get("name"), args


def _plain(v) -> str:
    s = str(v).strip().strip("`'\"").strip()
    return s.rstrip("/").lower() if isinstance(v, str) else s


def _schema_rule(name, args) -> str:
    from .tests import toolcall
    if name not in toolcall.SCHEMAS:
        return f"unknown tool {name!r}"
    if not isinstance(args, dict):
        return "arguments are not a JSON object"
    sch = toolcall.SCHEMAS[name]
    miss = [k for k in sch["required"] if k not in args]
    extra = [k for k in args if k not in sch["properties"]]
    if miss:
        return "missing required " + ",".join(miss)
    if extra:
        return "unknown key " + ",".join(extra)
    for k, v in args.items():
        p = sch["properties"][k]
        if "enum" in p and v not in p["enum"]:
            return f"{k}={v!r} not in enum"
        if not isinstance(v, toolcall.TYPES[p["type"]]) or (isinstance(v, bool) and p["type"] != "boolean"):
            return f"{k} has wrong type {type(v).__name__}"
    return "schema violation"


def classify(item: dict, tr: dict) -> tuple[str, str, str]:
    """(category, sub-label, detail) for one failing item."""
    m = item["metrics"]
    truth = tr["truth"]
    calls, text = parse_answer(item)
    name, args = _call_args(calls)
    n = m.get("n_calls", 0)
    if item.get("finish_reason") == "length":
        return "truncated", "", f"finish=length after {item.get('completion_tokens')} tokens"
    if n == 0:
        if REFUSAL_RE.search(text):
            return "no_call_refusal", "", text[:200]
        return "no_call_other", "", text[:200]
    if n > 1:
        return "multiple_calls", "", f"{n} calls"
    if not (m.get("json_ok") and m.get("schema_ok")):
        return "parse_error", _schema_rule(name, args) if calls else "", (text or json.dumps(args))[:200]
    if not m.get("tool_ok"):
        return "wrong_tool", "search_code-fallback" if name == "search_code" else (f"called {name}" if calls else "text-only (tool name not stored)"), \
            (json.dumps(args) if calls else text)[:200]
    if m.get("decoy_arg"):
        return "decoy_arg", "", json.dumps(args)[:200]
    bad = [k for k, v in truth["args"].items() if m.get(f"arg_{k}") is False]
    if calls is None:
        if truth["value"] and any(str(v) in text for v in truth["args"].values()):
            return "reasoning_ok_call_differs", "", text[:200]
        return "wrong_value", "text-only (args not stored): " + ",".join(bad), text[:200]
    present = [k for k in bad if k in args]
    if present:
        fmt = all(_plain(args[k]) == _plain(truth["args"][k]) for k in present)
        return "wrong_value", ("format_only " if fmt else "") + ",".join(present), \
            "; ".join(f"{k}={args[k]!r} (want {truth['args'][k]!r})" for k in present)
    if bad:
        return "missing_optional_arg", ",".join(bad), json.dumps(args)[:200]
    return "other", "", json.dumps(args)[:200]


# static wording check: the note wording against the ask wording, per scenario (read from toolcall._gen_* / _ASK_V2)
WORDING = {
    "create_ticket": "ask says `ticket` with a severity and a component; notes speak of `incidents` filed with a "
                     "severity / belonging to a component (different noun)",
    "read_file": "ask says `line range`; the note says `section of the runbook ... lines a to b` (reasonable)",
    "run_tests": "ask says `verbose setting`; the note says `verbose output set to true/false` (reasonable)",
    "get_config": "ask says `environment`; the note says `read from the X environment` (reasonable)",
    "search_code": "ask says `symbol` and `path prefix`; the notes say the same (reasonable)",
    "http_request": "ask says `HTTP method`; the note says `called with the HTTP method` (reasonable)",
}


def audit_item(iid: str, tr: dict) -> list:
    flags = []
    f, t, meta = tr["facts"], tr["truth"], tr["meta"]
    expected = 2
    if f["asked_notes"] != expected:
        flags.append({"rule": "i", "text": f"asked project has {f['asked_notes']} notes ({f['asked_kinds']}), "
                                           f"expected {expected}"})
    kinds = [n["kind"] for n in f["notes"] if n["asked"]]
    if len(set(kinds)) != len(kinds):
        flags.append({"rule": "i", "text": f"asked project has duplicate note kinds {kinds}"})
    for k, ds in t["decoys"].items():
        if k in t["args"] and any(type(d) is type(t["args"][k]) and d == t["args"][k] for d in ds):
            flags.append({"rule": "iii", "text": f"a decoy gives the same {k} value as the truth"})
    if t["tool"] == "create_ticket":
        flags.append({"rule": "ii", "text": WORDING["create_ticket"]})
    # (iv) values only derivable by combining notes: every truth value except the ask-given title must be quoted
    # verbatim by a note of the asked project
    asked_text = " ".join(n["text"] for n in f["notes"] if n["asked"])
    for k, v in t["args"].items():
        if k != "title" and str(v).lower() not in asked_text.lower():
            flags.append({"rule": "iv", "text": f"truth {k}={v!r} is not stated verbatim by the asked project's notes"})
    if t["tool"] == "create_ticket" and t["args"].get("title", "") not in f["final_user"]:
        flags.append({"rule": "iv", "text": "title not in the ask"})
    return flags


def analyze(results_dir: str, truth_path: str, decisions_path: str | None, out_dir: str) -> int:
    truth = _load(truth_path)["items"]
    decisions = _load(decisions_path) if decisions_path and os.path.exists(decisions_path) else {}
    runs = {r: _toolcall_items(_load(os.path.join(results_dir, r, "results.json"))) for r in RUNS}
    rows = []
    for r, st in runs.items():
        for iid, it in sorted(st.items()):
            if it["score"] < 1:
                cat, sub, detail = classify(it, truth[iid])
                rows.append({"run": r, "item_id": iid, "ctx": it["ctx"], "category": cat, "sub": sub,
                             "detail": detail, "completion_tokens": it.get("completion_tokens"),
                             "scenario": truth[iid]["meta"]["scenario"]})
    by_run = {r: Counter(x["category"] for x in rows if x["run"] == r) for r in RUNS}
    by_run_ctx = {r: {c: dict(Counter(x["category"] for x in rows if x["run"] == r and x["ctx"] == c))
                      for c in (32768, 131072)} for r in RUNS}
    subs = Counter((x["category"], x["sub"]) for x in rows)
    fails_per_item = {iid: sorted({x["run"] for x in rows if x["item_id"] == iid}) for iid in truth}
    audit = []
    for iid, tr in sorted(truth.items()):
        flags = audit_item(iid, tr)
        nf = len(fails_per_item[iid])
        if flags or nf >= 4:
            d = decisions.get(iid, {})
            audit.append({"item_id": iid, "scenario": tr["meta"]["scenario"], "fails_in_runs": nf, "flags": flags,
                          "decision": d.get("decision", "undecided"), "reason": d.get("reason", "")})
    quotes = defaultdict(list)
    for x in rows:
        if len(quotes[x["category"]]) < 5:
            quotes[x["category"]].append({k: x[k] for k in ("run", "item_id", "sub", "detail")})
    per_scenario = {s: {"items": sum(1 for t in truth.values() if t["meta"]["scenario"] == s),
                        "failures": sum(1 for x in rows if x["scenario"] == s)}
                    for s in sorted({t["meta"]["scenario"] for t in truth.values()})}
    out = {"runs": list(RUNS), "failing_items_per_run": {r: sum(by_run[r].values()) for r in RUNS},
           "by_run": {r: dict(c) for r, c in by_run.items()}, "by_run_ctx": by_run_ctx,
           "by_category_sub": {f"{c}|{s}": n for (c, s), n in sorted(subs.items())},
           "fails_per_item": {k: len(v) for k, v in fails_per_item.items()}, "per_scenario": per_scenario,
           "failures": rows, "audit": audit, "quotes": quotes}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "failure-analysis.json"), "w") as f:
        json.dump(out, f, indent=1)
    with open(os.path.join(out_dir, "failure-analysis.md"), "w") as f:
        f.write(analysis_md(out, truth))
    print(analysis_md(out, truth))
    return 0


def analysis_md(a: dict, truth: dict) -> str:
    cats = sorted({c for r in a["by_run"].values() for c in r})
    L = ["# Toolcall v2 failure analysis (six full2 runs, 60 items each)", "",
         "Generated by `python3 -m iq.toolcall_tools analyze`. One category per failing item, priority order as in "
         "`classify`.", "", "| category | " + " | ".join(a["runs"]) + " |", "|---|" + "---|" * len(a["runs"])]
    for c in cats:
        L.append(f"| {c} | " + " | ".join(str(a["by_run"][r].get(c, 0)) for r in a["runs"]) + " |")
    L.append("| **failing items** | " + " | ".join(str(a["failing_items_per_run"][r]) for r in a["runs"]) + " |")
    L += ["", "Per context (32K / 128K failing items):", ""]
    for r in a["runs"]:
        L.append(f"- {r}: " + ", ".join(f"{c // 1024}K {sum(v.values())}" for c, v in a["by_run_ctx"][r].items()))
    L += ["", "Sub-labels:", ""] + [f"- {k}: {n}" for k, n in a["by_category_sub"].items()]
    L += ["", "Failures per scenario (10 items per scenario, 5 at 32K and 5 at 128K, times 6 runs):", ""]
    for s, v in a["per_scenario"].items():
        L.append(f"- {s}: {v['failures']} failures over {v['items']} items x 6 runs")
    L += ["", "## Quoted failures", ""]
    for c, qs in a["quotes"].items():
        L.append(f"### {c}")
        for q in qs:
            L.append(f"- {q['run']} {q['item_id']} {q['sub']}: `{q['detail']}`")
        L.append("")
    L += ["## Items failing in 4 or more of 6 runs, and audit flags", "",
          "| item | scenario | fails | flags | decision | reason |", "|---|---|---|---|---|---|"]
    for x in a["audit"]:
        L.append(f"| {x['item_id']} | {x['scenario']} | {x['fails_in_runs']}/6 | "
                 + "; ".join(f"({f['rule']}) {f['text']}" for f in x["flags"]) + f" | {x['decision']} | {x['reason']} |")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ rescore
def rescore(results_dir: str, truth_path: str, analysis_path: str, out_dir: str, scorer: str = "norm") -> dict:
    """Write out_dir/<run>/results.json for every run. Returns {run: stats}."""
    from .tests import toolcall
    truth = _load(truth_path)["items"]
    dropped = {x["item_id"]: x["reason"] for x in _load(analysis_path)["audit"]
               if x["decision"] in ("ambiguous", "defective")}
    stats = {}
    for r in RUNS:
        res = _load(os.path.join(results_dir, r, "results.json"))
        new_items, not_rescorable, changed = [], [], []
        for it in res["items"]:
            if it["test"] != "toolcall":
                new_items.append(it)
                continue
            if it["item_id"] in dropped:
                continue
            calls, text = parse_answer(it)
            if calls is None:
                not_rescorable.append(it["item_id"])
                it = dict(it, metrics=dict(it["metrics"], score_strict=it["score"], scorer="strict-stored"))
                new_items.append(it)
                continue
            case = SimpleNamespace(case_id=it["item_id"], truth=truth[it["item_id"]]["truth"],
                                   meta=dict(truth[it["item_id"]]["meta"]))
            resp = {"tool_calls": calls, "finish_reason": it.get("finish_reason")}
            sc = toolcall.score(case, resp, scorer=scorer)["items"][0]
            m = dict(sc["metrics"], score_strict=it["score"])
            if sc["score"] != it["score"]:
                changed.append(it["item_id"])
            new_items.append(dict(it, score=sc["score"], metrics=m))
        res["items"] = new_items
        res["run"] = dict(res["run"], rescore={
            "kind": "post-hoc exploratory re-score; the pre-registered verdicts of the original runs stand",
            "scorer": scorer, "source": os.path.join(results_dir, r, "results.json"),
            "dropped": [{"item_id": k, "reason": v} for k, v in sorted(dropped.items())],
            "not_rescorable_text_only": not_rescorable, "changed": changed})
        d = os.path.join(out_dir, r)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "results.json"), "w") as f:
            json.dump(res, f, indent=1)
        n = sum(1 for i in new_items if i["test"] == "toolcall")
        stats[r] = {"n": n, "score": sum(i["score"] for i in new_items if i["test"] == "toolcall"),
                    "dropped": len(dropped), "not_rescorable": len(not_rescorable), "changed": changed}
        print(f"{r}: toolcall n={n} score={stats[r]['score']:.0f} dropped={len(dropped)} "
              f"text-only kept={len(not_rescorable)} changed={changed}")
    return stats


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="iq.toolcall_tools")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump")
    d.add_argument("--basalt-root", required=True)
    d.add_argument("--model", required=True)
    d.add_argument("--seed", type=int, default=1234)
    d.add_argument("--results-dir", required=True)
    d.add_argument("--out", required=True)
    a = sub.add_parser("analyze")
    a.add_argument("--results-dir", required=True)
    a.add_argument("--truth", required=True)
    a.add_argument("--decisions", default=None, help="JSON {item_id: {decision, reason}} written after reading the prompts")
    a.add_argument("--out", required=True)
    s = sub.add_parser("rescore")
    s.add_argument("--results-dir", required=True)
    s.add_argument("--truth", required=True)
    s.add_argument("--analysis", required=True, help="failure-analysis.json")
    s.add_argument("--out", required=True)
    s.add_argument("--scorer", default="norm", choices=("norm", "strict"))
    x = p.parse_args(argv)
    if x.cmd == "dump":
        return dump_truth(x.basalt_root, x.model, x.seed, x.results_dir, x.out)
    if x.cmd == "analyze":
        return analyze(x.results_dir, x.truth, x.decisions, x.out)
    rescore(x.results_dir, x.truth, x.analysis, x.out, x.scorer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
