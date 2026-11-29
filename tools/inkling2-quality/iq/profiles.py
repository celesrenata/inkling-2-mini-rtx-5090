"""Profiles, test metadata and time estimates (estimates only; nothing here was measured on this harness)."""
from __future__ import annotations

K = 1024
CTX_LABELS = {"32K": 32 * K, "64K": 64 * K, "128K": 128 * K, "256K": 256 * K, "500K": 500_000}
MANDATORY_ACC = ("needle", "crossfile", "contradiction", "toolcall", "codeedit")  # G1 pool
MANDATORY = MANDATORY_ACC + ("kld",)
OPTIONAL = ("retention",)
ALL_TESTS = ("needle", "crossfile", "contradiction", "retention", "toolcall", "codeedit", "kld")

PREFILL_TOK_S = 18800.0  # smoke run, 33K prompts: 18,300 to 19,400 t/s; deeper contexts are unmeasured
DECODE_TOK_S = 450.0  # smoke run server.log, per-request 420 to 560 t/s
ANSWER_TOKENS = 800  # smoke run mean 590 tg per request at a 2,048 cap; headroom for the longer caps
OVERHEAD_S = 0.5  # smoke run: 133 to 143 s for 37 prompts incl. start, about 3.6 s per prompt


def parse_context(s: str) -> list[int]:
    out = []
    for w in s.split(","):
        w = w.strip().upper()
        if not w:
            continue
        out.append(CTX_LABELS[w] if w in CTX_LABELS else int(w))
    return out


def request_seconds(ctx: int) -> float:
    """Estimated seconds for one request: prefill + ~1000 thinking+answer tokens + overhead."""
    return ctx / PREFILL_TOK_S + ANSWER_TOKENS / DECODE_TOK_S + OVERHEAD_S


# items per (test, ctx) filled in by the test modules' profile tables (FEAT-002..004); the counts below are the
# plan's totals and are used by `list`.
PROFILES = {
    "smoke": {"contexts": [32 * K], "budget_seconds": 900,
              "prompts": {"needle": 4, "crossfile": 10, "contradiction": 8, "toolcall": 8, "codeedit": 6, "kld": 1}},
    "full": {"contexts": [32 * K, 64 * K, 128 * K, 256 * K], "budget_seconds": None,
             "prompts": {"needle": 19, "crossfile": 120, "contradiction": 72, "retention": 16, "toolcall": 60,
                         "codeedit": 16, "kld": 4}},
}

# Items per (test, context) from plan.md. needle: prompts (8 needles each); kld: 1 stream per context; codeedit: cases.
ITEMS = {
    "smoke": {"needle": {32 * K: 4}, "crossfile": {32 * K: 10}, "contradiction": {32 * K: 8},
              "toolcall": {32 * K: 8}, "codeedit": {32 * K: 6}, "kld": {32 * K: 1}},
    "full": {"needle": {32 * K: 6, 64 * K: 6, 128 * K: 4, 256 * K: 3},
             "crossfile": {32 * K: 40, 64 * K: 40, 128 * K: 40},
             "contradiction": {32 * K: 24, 64 * K: 24, 128 * K: 24},
             "retention": {32 * K: 16},
             "toolcall": {32 * K: 30, 128 * K: 30},
             "codeedit": {32 * K: 16, 128 * K: 8},
             "kld": {32 * K: 1, 64 * K: 1, 128 * K: 1, 256 * K: 1}},
}
# ---- profile full2 (statistical-power redesign; counts from results/2026-11-29-quality-power/power-design.json, a
# SIMULATION built from the observed `full` results). `full` above is unchanged so old results stay comparable.
PROFILES["full2"] = {"contexts": [32 * K, 64 * K, 128 * K, 256 * K], "budget_seconds": None,
                     "prompts": {"needle": 19, "crossfile": 120, "contradiction": 72, "retention": 16, "toolcall": 60,
                                 "codeedit": 30, "kld": 4}}
ITEMS["full2"] = {"needle": {32 * K: 6, 64 * K: 6, 128 * K: 4, 256 * K: 3},
                  "crossfile": {32 * K: 40, 64 * K: 40, 128 * K: 40},
                  "contradiction": {32 * K: 24, 64 * K: 24, 128 * K: 24},
                  "retention": {32 * K: 16},
                  "toolcall": {32 * K: 30, 128 * K: 30},
                  "codeedit": {32 * K: 20, 128 * K: 10},
                  "kld": {32 * K: 1, 64 * K: 1, 128 * K: 1, 256 * K: 1}}
# builder options per profile and test (profiles not listed use the builders' defaults = `full`)
BUILD_OPTS = {"full2": {"needle": {"needles_per_prompt": 3}, "toolcall": {"variant": "v2"},
                        "codeedit": {"variant": "v2"}}}
# max_tokens per test (raised because 93% of the discordant needle items involved a reply cut by finish=length)
MAX_TOKENS_OVERRIDE = {"full2": {"needle": 12288, "crossfile": 12288}}
MAX_CONTEXT_HEADROOM_BY_PROFILE = {"full2": 13312}
# mean completion tokens per request per test: the largest of the four measured `full` runs, rounded up (estimate
# input only; used by estimate_seconds when profile == "full2")
ANSWER_TOKENS_BY_TEST = {"needle": 3100, "crossfile": 1100, "contradiction": 600, "retention": 430, "toolcall": 150,
                         "codeedit": 1150}
# ---- profile full3 = full2 with the expanded toolcall (variant v3: twelve tool schemas, 36 project names, 125 items at
# 32K + 20 at 128K + 5 at 256K = 150 clusters; the counts follow from the calibration written in
# docs/quality.md, "full3"). `full` and `full2` above are unchanged.
PROFILES["full3"] = {"contexts": [32 * K, 64 * K, 128 * K, 256 * K], "budget_seconds": None,
                     "prompts": dict(PROFILES["full2"]["prompts"], toolcall=150)}
ITEMS["full3"] = dict(ITEMS["full2"], toolcall={32 * K: 125, 128 * K: 20, 256 * K: 5})
BUILD_OPTS["full3"] = {"needle": {"needles_per_prompt": 3}, "toolcall": {"variant": "v3"},
                       "codeedit": {"variant": "v2"}}
MAX_TOKENS_OVERRIDE["full3"] = dict(MAX_TOKENS_OVERRIDE["full2"], toolcall=12288)  # 3 full2 toolcall replies hit 6,144
MAX_CONTEXT_HEADROOM_BY_PROFILE["full3"] = 13312
# ---- profile click1: the package-level code-edit tasks on the vendored pallets/click 8.5.1 (codeedit variant "click",
# iq/codeedit_click.py), the third repository (D-6). 32K holds the tasks whose file fits (not core.py); 128K holds all.
PROFILES["click1"] = {"contexts": [32 * K, 128 * K], "budget_seconds": None, "prompts": {"codeedit": 36}}
ITEMS["click1"] = {"codeedit": {32 * K: 18, 128 * K: 18}}
BUILD_OPTS["click1"] = {"codeedit": {"variant": "click"}}
MAX_CONTEXT_HEADROOM_BY_PROFILE["click1"] = 13312
# per-profile overrides of ANSWER_TOKENS_BY_TEST (estimate input only). toolcall: the largest per-format mean over the
# 60 items of the five full2 runs (k8v4 1,038, f6 1,033; 32K means 601-822, 128K means 576-1,403), rounded up.
ANSWER_TOKENS_BY_PROFILE = {"full3": {"toolcall": 1050}}
ESTIMATE_PROFILES = ("full2", "full3")  # profiles whose estimate uses the per-test completion-token table
# measured wall seconds of the five full2 runs (mean 2,587 s) over the estimate of the full2 plan with the full3
# toolcall rule (1,050 tokens: 2,299 s): the estimate runs about 12.5% low
MEASURED_OVER_ESTIMATE = 1.125


def answer_tokens(profile: str, test: str) -> int:
    return ANSWER_TOKENS_BY_PROFILE.get(profile, {}).get(test, ANSWER_TOKENS_BY_TEST[test])


RUN_ORDER = ("needle", "crossfile", "contradiction", "retention", "toolcall", "codeedit", "kld")
SMOKE_KLD_ROWS = 1024
SMOKE_BUDGET_SECONDS = 900
ENGINE_START_SECONDS = 30.0  # estimate per engine/server start (docs: about 5-60 s)
MAX_CONTEXT_HEADROOM = 9216  # default --max-context = largest context + answer room (max_tokens up to 8192, plus margin)
def max_context_headroom(profile: str) -> int:
    return MAX_CONTEXT_HEADROOM_BY_PROFILE.get(profile, MAX_CONTEXT_HEADROOM)
def plan_items(profile: str, tests=None, contexts=None) -> dict:
    """{test: {ctx: n}} for a profile, optionally restricted to tests and contexts. A context outside the profile
    table uses the largest count of that test."""
    table = ITEMS[profile]
    out = {}
    for t in RUN_ORDER:
        if t not in table or (tests is not None and t not in tests):
            continue
        row = table[t]
        if contexts is None:
            out[t] = dict(row)
        else:
            out[t] = {c: row.get(c, max(row.values())) for c in contexts}
    return out
def estimate_seconds(plan: dict, profile: str = "smoke") -> float:
    """Estimated wall time (an estimate from documented speeds, not a measurement)."""
    total, starts = 0.0, 0
    chat = [t for t in plan if t != "kld"]
    if chat:
        starts += 1
    for t in chat:
        for c, n in plan[t].items():
            if profile in ESTIMATE_PROFILES:
                total += n * (c / PREFILL_TOK_S + answer_tokens(profile, t) / DECODE_TOK_S + OVERHEAD_S)
            else:
                total += n * request_seconds(c)
    if "kld" in plan:
        starts += 1
        rows = SMOKE_KLD_ROWS if profile == "smoke" else 3072
        for c, n in plan["kld"].items():
            total += n * (c / PREFILL_TOK_S + rows / DECODE_TOK_S)
    return total + starts * ENGINE_START_SECONDS
