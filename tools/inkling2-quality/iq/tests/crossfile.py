"""Test 2: cross-file reference. Seeded constructed modules (call site A, function B with a default parameter,
constant C) sit >= 25% depth apart among real corpus files, with decoy copies (same names, other values) in a
`legacy_*` package. 2-file questions: A calls B whose default is a literal. 3-file: B's default is a constant in C.
Truth by construction; scorer is an exact normalised literal match."""
from __future__ import annotations
import re
from .. import rng as rngmod
from .common import corpus, insert_blocks, make_case, text_of

NAME = "crossfile"
MAX_TOKENS = 2048
VERBS = ["plan", "route", "pack", "merge", "split", "ship", "scan", "queue"]
NOUNS = ["shard", "ledger", "chunk", "batch", "frame", "lease", "token", "window"]
PARAMS = ["window", "quota", "budget", "limit", "margin", "stride", "ttl", "slots"]
PKGS = ["svc", "core", "node", "edge", "hub"]
MIN_GAP = 0.25


def _gap_positions(r, k: int) -> list:
    """k fractions in [0.02, 0.98], consecutive gaps >= MIN_GAP (k=2 or 3)."""
    p = [r.uniform(0.02, 0.98 - MIN_GAP * (k - 1) - 0.02)]
    for i in range(1, k):
        lo = p[-1] + MIN_GAP + 0.01
        hi = 0.98 - MIN_GAP * (k - 1 - i)
        p.append(r.uniform(lo, max(lo, hi)))
    return p


def _modules(pkg, a, b, c, func, noun, param, const, value, three: bool) -> dict:
    out = {}
    if three:
        out["c"] = f'# file: {pkg}/{c}.py\n"""Tunable limits for {noun} handling."""\n{const} = {value}\n\n'
        default = const
        imp = f"from .{c} import {const}\n"
    else:
        default, imp = str(value), ""
    out["b"] = (f"# file: {pkg}/{b}.py\n{imp}\n\ndef {func}(job, {param}={default}):\n"
                f"    return job[:{param}]\n\n")
    out["a"] = (f"# file: {pkg}/{a}.py\nfrom .{b} import {func}\n\n\ndef run_{noun}(job):\n"
                f"    return {func}(job)\n\n")
    return out


def build(ctx: int, seed: int, n: int, counter) -> list:
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one(ctx, seed, i, counter, b), MAX_TOKENS) for i in range(n)]


def _one(ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME, ctx, idx)
    three = idx % 2 == 1
    verb, noun, param = r.choice(VERBS), r.choice(NOUNS), r.choice(PARAMS)
    pkg = r.choice(PKGS) + f"_{r.randint(10, 99)}"
    mods = [f"mod_{r.randint(100, 999)}" for _ in range(3)]
    func, const = f"{verb}_{noun}", f"{noun.upper()}_{param.upper()}"
    vals = r.sample(range(101, 9999), 3)
    value = vals[0]
    decoy_vals = vals[1:]
    real = _modules(pkg, *mods, func, noun, param, const, value, three)
    roles = ["a", "b", "c"][:3 if three else 2]
    pos = _gap_positions(r, len(roles))
    r.shuffle(roles)  # which file comes first is random
    blocks = [(p, real[ro]) for p, ro in zip(pos, roles)]
    decoys = []
    for dv in decoy_vals[:2]:
        dm = _modules(f"legacy_{pkg}", *mods, func, noun, param, const, dv, three)
        for ro in dm:
            if ro != "a":  # decoys are copies of B (and C); the call site stays unique
                blocks.append((r.uniform(0.03, 0.97), dm[ro]))
        decoys.append(dv)
    filler, _ = corpus().filler(counter, budget, r)
    doc, depths = insert_blocks(filler, blocks)
    assert doc.count(f"def {func}(job, {param}=") == 3 and doc.count(f"def run_{noun}(") == 1
    real_depths = {ro: depths[i] for i, ro in enumerate(roles)}
    ds = sorted(real_depths.values())
    assert all(b - a >= MIN_GAP - 0.01 for a, b in zip(ds, ds[1:])), real_depths
    if three:
        q = (f"In package `{pkg}`, `run_{noun}` in {mods[0]}.py calls `{func}` (from {mods[1]}.py) without a "
             f"`{param}` argument, and `{func}` takes its default for `{param}` from a constant defined in "
             f"{mods[2]}.py of the same package. Ignore the `legacy_{pkg}` package. What value does `{func}` use "
             f"for `{param}` in that call?")
    else:
        q = (f"In package `{pkg}`, `run_{noun}` in {mods[0]}.py calls `{func}` from {mods[1]}.py without a "
             f"`{param}` argument. Ignore the `legacy_{pkg}` package. What value does `{func}` use for "
             f"`{param}` in that call?")
    q += " Answer with only the literal value."
    meta = {"files": 3 if three else 2, "depths": {k: round(v, 4) for k, v in real_depths.items()},
            "min_gap": round(min(b - a for a, b in zip(ds, ds[1:])), 4)}
    return [{"role": "user", "content": doc + "\n\n" + q}], {"answer": str(value), "decoys": [str(d) for d in decoys]}, meta


def norm(s: str) -> str:
    s = s.strip().strip("`'\"").strip().rstrip(".").strip("`'\"")
    return re.sub(r"\s+", "", s).lower()


def score(case, response) -> dict:
    text = text_of(response)
    truth, decoys = case.truth["answer"], case.truth["decoys"]
    ok = norm(text) == norm(truth)
    nums = set(re.findall(r"(?<![\w.])\d+(?![\w])", text))
    if not ok and text.strip():  # tolerate a sentence, but only when the truth is the sole known value in it
        ok = truth in nums and not (nums & set(decoys))
    confused = (not ok) and bool(nums & set(decoys))
    return {"items": [{"item_id": case.case_id, "score": 1.0 if ok else 0.0,
                       "metrics": {"decoy_confusion": 1.0 if confused else 0.0, "files": case.meta["files"]}}]}


def oracle(case) -> str:
    return case.truth["answer"]


def decoy_echo(case) -> str:
    return case.truth["decoys"][0]
