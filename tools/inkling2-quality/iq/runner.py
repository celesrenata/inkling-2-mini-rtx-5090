"""`run`: build prompts, drive one chat server for tests 1-6 and one raw engine for test 7, write results.json
incrementally (resumable on a matching run signature) and summary.md. Nothing here needs a GPU except the real
server/engine it launches."""
from __future__ import annotations
import dataclasses
import hashlib
import json
import os
import sys
import time

from . import pairing, profiles, report, runinfo, splits
from .engine import EngineError, EngineScorer
from .server import ChatClient, ServerProcess
from .tests import REGISTRY, kld
from .tokens import TokenCounter

MAX_CONSECUTIVE_HTTP_ERRORS = 3
_CASES: dict = {}


class RunError(Exception):
    pass


class BudgetExceeded(Exception):
    pass


def build_cases(test: str, ctx: int, seed: int, n: int, counter, opts: dict | None = None) -> list:
    key = (test, ctx, seed, n, bool(counter.approx), id(counter) if not counter.approx else 0,
           json.dumps(opts or {}, sort_keys=True))
    if key not in _CASES:
        _CASES[key] = REGISTRY[test].build(ctx, seed, n, counter, **(opts or {}))
    return _CASES[key]


def _tests_for(a) -> list[str]:
    tests = a.tests
    if tests:
        for t in tests:
            if t not in profiles.ALL_TESTS:
                raise RunError(f"unknown test {t!r}; tests: {','.join(profiles.ALL_TESTS)}")
    return tests


def resolve(a, overrides: dict | None = None) -> dict:
    """Profile name, contexts, per-(test, ctx) item counts, max-context, budget. `overrides` (selftest only) can
    replace 'items' (and so the contexts) while keeping the profile name."""
    prof = profiles.PROFILES[a.profile]
    ctxs = a.context
    plan = profiles.plan_items(a.profile, _tests_for(a), ctxs)
    if overrides and "items" in overrides:
        plan = overrides["items"]
    all_ctx = sorted({c for row in plan.values() for c in row})
    max_context = a.max_context or (max(all_ctx) + profiles.max_context_headroom(a.profile) if all_ctx else 0)
    budget = a.budget_seconds if a.budget_seconds is not None else (
        prof["budget_seconds"] if a.profile == "smoke" else None)
    return {"profile": a.profile, "plan": plan, "contexts": all_ctx, "max_context": max_context,
            "budget_seconds": budget}


def make_counter(a):
    """Exact tokenizer when --basalt-root (or the engine's tree) and a real pack exist; otherwise approximate."""
    if getattr(a, "endpoint", None):
        if getattr(a, "dry_run", False):  # a dry run contacts nothing; sizes are approximate
            return TokenCounter.approximate("dry run: endpoint tokenizer not contacted")
        return TokenCounter.remote(a.tokenize_url or a.endpoint)
    root = a.basalt_root or (os.path.dirname(os.path.dirname(os.path.abspath(a.engine_bin))))
    if os.path.isdir(root) and os.path.isfile(a.model):
        return TokenCounter.create(root, a.model)
    return TokenCounter.approximate("--model or Basalt tree not found")


def request_options(a) -> tuple[str | None, float | None]:
    """(effort, temperature) as sent: 'default' omits the field (None). The default run is effort low, temperature 0."""
    effort = getattr(a, "effort", "low")
    temp = str(getattr(a, "temperature", "0"))
    if temp == "default":
        return (None if effort == "default" else effort), None
    try:
        t = float(temp)
    except ValueError:
        raise RunError(f"--temperature must be a number or 'default', got {temp!r}")
    return (None if effort == "default" else effort), t
def _capped(case, cap: int | None):
    """A copy of the case with max_tokens set to the profile's cap (the prompt and its hash are unaffected)."""
    return case if cap is None else dataclasses.replace(case, max_tokens=cap)
def _chat_cases(rs: dict, a, counter) -> dict:
    out = {}
    for t, row in rs["plan"].items():
        if t == "kld":
            continue
        opts = profiles.BUILD_OPTS.get(rs["profile"], {}).get(t)
        split = getattr(a, "split", None)
        if t == "codeedit" and split and splits.task_ids(split) is not None:
            opts = dict(opts or {}, task_ids=splits.task_ids(split, (opts or {}).get("variant", "v2")))
        cap = profiles.MAX_TOKENS_OVERRIDE.get(rs["profile"], {}).get(t)
        out[t] = [(ctx, _capped(c, cap)) for ctx, n in sorted(row.items())
                  for c in build_cases(t, ctx, a.seed, n, counter, opts)]
    return out


def prompt_hash_table(cases: dict, rs: dict, a, counter) -> dict:
    table = {t: {c.case_id: c.prompt_hash for _, c in lst} for t, lst in cases.items()}
    if "kld" in rs["plan"]:
        table["kld"] = {str(c): "built at run time from the exact tokenizer" for c in rs["plan"]["kld"]}
    return table


def plan_text(rs: dict, a, table: dict, est: float, counter) -> str:
    L = [f"inkling2-quality run plan: profile={rs['profile']} kv={a.kv} seed={a.seed} max-context={rs['max_context']}",
         f"token counter: {'approximate (chars/3.4)' if counter.approx else 'exact'}"]
    for t, row in rs["plan"].items():
        n_hash = len(table.get(t, {})) if t != "kld" else 0
        L.append(f"  {t:<14} " + ", ".join(f"{c // 1024}K x{n}" for c, n in sorted(row.items()))
                 + (f"  ({n_hash} prompt hashes)" if t != "kld" else "  (raw engine, one stream per context)"))
    L.append(f"estimated wall time: {est:.0f} s (ESTIMATE from documented speeds, not a measurement)")
    if rs["budget_seconds"]:
        L.append(f"hard budget: {rs['budget_seconds']:.0f} s" + ("  OVER BUDGET" if est > rs["budget_seconds"] else ""))
    if rs["profile"] == "smoke":
        L.append(report.SMOKE_TEXT)
    return "\n".join(L)


def _run_info(a, rs, table, counter, argv, no_gpu_query=False) -> dict:
    ep = getattr(a, "endpoint", None)
    info = runinfo.collect(argv=argv, engine_bin=a.engine_bin, model=(f"endpoint:{ep}" if ep else a.model), kv=a.kv, context=rs["contexts"],
                           max_context=rs["max_context"], seed=a.seed, engine_args=a.engine_arg,
                           basalt_root=a.basalt_root, python=a.python, profile=rs["profile"], prompt_hashes=table,
                           token_info=counter.info(), gpu=not (a.dry_run or no_gpu_query))
    info["effort"] = a.effort
    info["plan"] = {t: {str(c): n for c, n in row.items()} for t, row in rs["plan"].items()}
    extra = ""
    if rs["profile"] in profiles.BUILD_OPTS:  # `full` and `smoke` signatures stay as they were
        info["build_opts"] = profiles.BUILD_OPTS[rs["profile"]]
        info["max_tokens_override"] = profiles.MAX_TOKENS_OVERRIDE.get(rs["profile"], {})
        extra = json.dumps([info["build_opts"], info["max_tokens_override"]], sort_keys=True)
    opts = [x for x in (("effort", a.effort) if a.effort == "default" else None,
                        ("temperature", str(a.temperature)) if str(getattr(a, "temperature", "0")) != "0" else None)
            if x]
    if opts:  # recorded (and part of the signature) only when non-default, so existing signatures hold
        info.update(opts)
        extra += json.dumps(opts)
    split, label = getattr(a, "split", None), getattr(a, "label", None)
    if split or label:  # recorded (and part of the signature) only when set, so older signatures are unchanged
        info["split"], info["label"] = split, label
        extra += json.dumps([split, label])
    info["signature"] = hashlib.sha256(
        (runinfo.signature(info) + json.dumps(info["plan"], sort_keys=True) + extra).encode()).hexdigest()
    return info


def _save(res: dict, out: str) -> None:
    report.write_results(res, out)
    report.write_summary(res, out)


def _answer_text(r: dict) -> str:
    """The reply text for results.json; a tool-call reply with no content is stored as its tool_calls JSON."""
    if r.get("content"):
        return r["content"]
    if r.get("tool_calls"):
        return json.dumps(r["tool_calls"])
    return ""
def only_hashes(a) -> set | None:
    """The prompt hashes a run is restricted to (--only-hashes: a comma list or a fixture file), or None for all."""
    spec = getattr(a, "only_hashes", None)
    if not spec:
        return None
    if os.path.isfile(spec):
        roles = getattr(a, "only_roles", None)
        with open(spec, encoding="utf-8") as f:
            items = json.load(f)["items"]
        return {i["prompt_hash"] for i in items if not roles or i.get("role") in roles}
    return {h for h in spec.split(",") if h}
def _score_chat(client, rs, a, cases: dict, res: dict, out: str, t0: float) -> None:
    done = report.done_hashes(res)
    only = only_hashes(a)
    effort, temperature = request_options(a)
    errors = 0
    for test, lst in cases.items():
        mod = REGISTRY[test]
        for ctx, case in lst:
            if case.prompt_hash in done or (only is not None and case.prompt_hash not in only):
                continue
            if rs["budget_seconds"] and time.time() - t0 > rs["budget_seconds"]:
                raise BudgetExceeded(f"budget of {rs['budget_seconds']:.0f} s used before {case.case_id}")
            tools = case.meta.get("tools") if test == "toolcall" else None
            r = client.chat(case.messages, seed=a.seed, max_tokens=case.max_tokens, effort=effort, tools=tools,
                            temperature=temperature, model=getattr(client, "served_model", None))
            if r["capacity_refused"]:
                report.add_refused(res, test=test, ctx=ctx, item_id=case.case_id, prompt_hash=case.prompt_hash,
                                   note=str(r["error"])[:200])
            else:
                errors = errors + 1 if (not r["ok"]) else 0
                if errors >= MAX_CONSECUTIVE_HTTP_ERRORS:
                    _save(res, out)
                    raise RunError(f"{errors} consecutive HTTP failures, last: {r['error']}")
                skey = pairing.semantic_key(test, case.truth)
                for it in mod.score(case, r)["items"]:
                    m = dict(it.get("metrics") or {})
                    if not r["ok"]:
                        m["http_error"] = True
                    report.add_item(res, test=test, ctx=ctx, item_id=it["item_id"], cluster=case.cluster,
                                    prompt_hash=case.prompt_hash, score=it["score"], metrics=m,
                                    answer=_answer_text(r), finish_reason=r.get("finish_reason"),
                                    # a reply cut at max_tokens keeps its reasoning's last 2,000 chars (answer loop or
                                    # re-opened thinking: gate T diagnosis); other replies store none
                                    reasoning_tail=((r.get("reasoning") or "")[-2000:] or None)
                                    if r.get("finish_reason") == "length" else None,
                                    completion_tokens=r.get("completion_tokens"), semantic_key=skey,
                                    prompt_tokens=r.get("prompt_tokens"), seconds=round(r.get("seconds") or 0.0, 3),
                                    timings=r.get("timings"))
            _save(res, out)


def _score_kld(rs, a, counter, res: dict, out: str, t0: float) -> None:
    ctxs = sorted(rs["plan"]["kld"])
    todo = [c for c in ctxs if (res["kld"].get(str(c)) or {}).get("status") not in ("ok", "capacity_refused")]
    if not todo:
        return
    if getattr(a, "endpoint", None):
        raise RunError("test 7 (kld) needs a raw Basalt engine; it is unavailable with --endpoint")
    if getattr(counter, "_tok", None) is None:
        raise RunError("test 7 (kld) needs the exact tokenizer: pass --basalt-root and --model (a real pack) "
                       "with `regex` installed, or leave kld out with --tests")
    kdir = os.path.join(out, "kld")
    os.makedirs(kdir, exist_ok=True)
    sc = EngineScorer(engine_bin=a.engine_bin, model=a.model, max_context=rs["max_context"], kv=a.kv,
                      rows_path=os.path.join(kdir, "engine-rows.raw"), engine_args=a.engine_arg,
                      log_path=os.path.join(out, "engine.log"))
    sc.start()
    pool = sc.kv_pool()
    if pool:
        print(f"kld: engine KV pool {pool['positions']} positions ({pool['mib']:.0f} MiB), one slot reaches "
              f"{pool['slot_reach']}; streams longer than that are refused by the engine")
        short = [c for c in todo if c > pool["slot_reach"]]
        if short:
            print(f"kld: WARNING contexts {short} exceed the pool; expect capacity_refused (free VRAM, see "
                  "docs/quality.md 'KLD capacity_refused')", file=sys.stderr)
    try:
        for c in todo:
            if rs["budget_seconds"] and time.time() - t0 > rs["budget_seconds"]:
                raise BudgetExceeded(f"budget of {rs['budget_seconds']:.0f} s used before kld ctx {c}")
            stream = kld.build_stream(c, a.seed, counter)
            copy_rows = kld.COPY
            if rs["profile"] == "smoke":  # 1,024 scored rows, all in the unseen tail
                stream["first"] = len(stream["ids"]) - 1 - profiles.SMOKE_KLD_ROWS
                copy_rows = 0
            entry = kld.score_to_files(sc, stream, os.path.join(kdir, f"rows-{c}.txt"),
                                       os.path.join(kdir, f"ids-{c}.json"))
            entry["copy_rows"] = copy_rows
            res["kld"][str(c)] = entry
            _save(res, out)
    finally:
        sc.stop()


def run(a, *, client=None, counter=None, overrides: dict | None = None, argv: list[str] | None = None) -> int:
    """`client` and `counter` are injection points for the selftest; a real run leaves them None."""
    try:
        split = getattr(a, "split", None)
        if split:
            splits.check_seed(split, a.seed)
            if split == "holdout" and not getattr(a, "label", None):
                raise RunError("--split holdout needs --label (the holdout runs once per label)")
        request_options(a)
        rs = resolve(a, overrides)
        counter = counter or make_counter(a)
        cases = _chat_cases(rs, a, counter)
    except (RunError, KeyError, AssertionError, splits.SplitError) as e:
        print(f"run: {e!r}", file=sys.stderr)
        return 2
    table = prompt_hash_table(cases, rs, a, counter)
    est = profiles.estimate_seconds(rs["plan"], rs["profile"])
    print(plan_text(rs, a, table, est, counter))
    if a.dry_run:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "plan.json"), "w") as f:
            json.dump({"profile": rs["profile"], "kv": a.kv, "seed": a.seed, "max_context": rs["max_context"],
                       "estimated_seconds": est, "estimate_note": "estimate, not a measurement",
                       "prompt_hashes": table}, f, indent=1)
        print(f"dry run: nothing started; prompt hashes written to {os.path.join(a.out, 'plan.json')}")
        return 0
    info = _run_info(a, rs, table, counter, argv if argv is not None else sys.argv, client is not None)
    res_path = os.path.join(a.out, "results.json")
    if os.path.exists(res_path):
        res = report.load_results(a.out)
        if res["run"].get("signature") != info["signature"]:
            print(f"run: {res_path} exists with a different run signature; use a new --out", file=sys.stderr)
            return 2
        print(f"resuming: {len(report.done_hashes(res))} prompts already done")
    else:
        if getattr(a, "split", None) == "holdout":  # before any request; a resumed run is the same registered run
            try:
                splits.register_holdout(getattr(a, "holdout_ledger", None) or splits.DEFAULT_LEDGER, a.label,
                                        info["signature"])
            except splits.SplitError as e:
                print(f"run: {e}", file=sys.stderr)
                return 2
        res = report.new_results(info)
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    server = None
    try:
        chat_cases = {t: v for t, v in cases.items()}
        if chat_cases and any(c.prompt_hash not in report.done_hashes(res) for v in chat_cases.values() for _, c in v):
            if client is None and getattr(a, "endpoint", None):
                client = ChatClient(a.endpoint)
                client.served_model = a.served_model
                client.wait_ready(120.0)
            if client is None:
                server = ServerProcess(py=a.python, engine_bin=a.engine_bin, model=a.model, port=a.port,
                                       max_context=rs["max_context"], kv=a.kv, engine_args=a.engine_arg,
                                       basalt_root=a.basalt_root, log_path=os.path.join(a.out, "server.log"))
                client = server.start()
            _score_chat(client, rs, a, chat_cases, res, a.out, t0)
        if "kld" in rs["plan"]:
            if server is not None:
                # the raw KLD engine needs the whole card; the server's engine would hold its VRAM
                server.stop()
                server = None
            _score_kld(rs, a, counter, res, a.out, t0)
        res["complete"] = True
        res["seconds"] = time.time() - t0
        _save(res, a.out)
    except BudgetExceeded as e:
        res["complete"] = False
        res["aborted"] = str(e)
        _save(res, a.out)
        print(f"run: ABORTED, {e}; partial results saved", file=sys.stderr)
        return 3
    except (RunError, EngineError) as e:
        res["complete"] = False
        res["aborted"] = str(e)
        _save(res, a.out)
        print(f"run: {e}", file=sys.stderr)
        return 2
    finally:
        if server is not None:
            server.stop()
    print(f"done in {res['seconds']:.0f} s; results in {os.path.join(a.out, 'results.json')}")
    if rs["profile"] == "smoke":
        print(report.SMOKE_TEXT)
    return 0
