"""Test 1: multi-needle. 8 access-code notes (targets) and 8 look-alike distractors in a filler of real corpus
files. The question lists the 8 target projects. Per needle: the exact code on the asked project's line.
Pattern: qwen/scripts/needle_test.py."""
from __future__ import annotations
from .. import rng as rngmod
from .common import corpus, insert_blocks, make_case, text_of, word_re

NAME = "needle"
MAX_TOKENS = 6144
PAIRS = [("amber", "ambre"), ("basalt", "bazalt"), ("cobalt", "colbat"), ("dune", "dunes"), ("ember", "embir"),
         ("fjord", "fjorde"), ("garnet", "granet"), ("harbor", "harbour"), ("indigo", "indiga"),
         ("juniper", "junipar"), ("krypton", "kripton"), ("lagoon", "lagoom"), ("marble", "marbel"),
         ("nimbus", "nimbas"), ("onyx", "onix"), ("pumice", "pumise")]
FORMATS = ("comment", "constant", "docstring", "config")
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def note(fmt: str, name: str, code: str) -> str:
    if fmt == "comment":
        return f"# NOTE: the access code for project {name} is {code}.\n"
    if fmt == "constant":
        return f'{name.upper()}_ACCESS_CODE = "{code}"\n'
    if fmt == "docstring":
        return f'"""Project {name} access code: {code}"""\n'
    return f"project.{name}.access_code = {code}\n"


def _code(r, used: set) -> str:
    while True:
        c = r.choice(LETTERS) + r.choice(LETTERS) + f"{r.randint(0, 99999):05d}"
        if c not in used:
            used.add(c)
            return c


def build(ctx: int, seed: int, n: int, counter, needles_per_prompt: int = 8) -> list:
    """needles_per_prompt=8 reproduces the `full` profile exactly; the number of distractors equals the number of needles."""
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one(ctx, seed, i, counter, b, needles_per_prompt),
                      MAX_TOKENS)
            for i in range(n)]


def _one(ctx, seed, idx, counter, budget, k=8):
    r = rngmod.rng(seed, NAME, ctx, idx)
    pairs = r.sample(PAIRS, k)
    used: set = set()
    needles = [{"name": t, "code": _code(r, used), "lookalike": d, "distractor_code": _code(r, used)}
               for t, d in pairs]
    fmts = (list(FORMATS) * -(-k // 4))[:k]
    r.shuffle(fmts)
    t_dec = r.sample(range(10), k)  # stratified: k distinct deciles of 10
    d_dec = r.sample(range(10), k)
    blocks = []
    for j, nd in enumerate(needles):
        nd["format"] = fmts[j]
        blocks.append(((t_dec[j] + r.uniform(0.1, 0.9)) / 10, note(fmts[j], nd["name"], nd["code"])))
    for j, nd in enumerate(needles):
        blocks.append(((d_dec[j] + r.uniform(0.1, 0.9)) / 10, note(r.choice(FORMATS), nd["lookalike"],
                                                                     nd["distractor_code"])))
    filler, _ = corpus().filler(counter, budget, r)
    doc, depths = insert_blocks(filler, blocks)
    for j, nd in enumerate(needles):
        nd["depth"] = round(depths[j], 4)
        nd["distractor_depth"] = round(depths[k + j], 4)
        assert doc.count(nd["code"]) == 1 and doc.count(nd["distractor_code"]) == 1
    names = ", ".join(nd["name"] for nd in needles)
    q = ("The code above contains access-code notes for several projects, in different formats. Similarly named "
         "projects have different codes, so match names exactly.\n"
         f"Give the access code of each of these projects: {names}.\n"
         "Answer with exactly one line per project in the form `project: code`, in the order listed. "
         "Output nothing else.")
    return [{"role": "user", "content": doc + "\n\n" + q}], {"needles": needles}, {
        "n_targets": k, "n_distractors": k, "target_deciles": sorted(t_dec)}


def score(case, response) -> dict:
    text = text_of(response)
    lines = text.splitlines()
    items = []
    for k, nd in enumerate(case.truth["needles"]):
        nre = word_re(nd["name"])
        cre, dre = word_re(nd["code"]), word_re(nd["distractor_code"])
        mine = [ln for ln in lines if nre.search(ln)]
        ok = any(cre.search(ln) and not dre.search(ln) for ln in mine)
        confused = (not ok) and any(dre.search(ln) for ln in mine)
        items.append({"item_id": f"{case.case_id}:{k}", "score": 1.0 if ok else 0.0,
                      "metrics": {"depth": nd["depth"], "format": nd["format"], "confused": 1.0 if confused else 0.0,
                                  "distractor_in_answer": 1.0 if dre.search(text) else 0.0}})
    return {"items": items}


def oracle(case) -> str:
    return "\n".join(f"{nd['name']}: {nd['code']}" for nd in case.truth["needles"])


def distractor_echo(case) -> str:
    return "\n".join(f"{nd['name']}: {nd['distractor_code']}" for nd in case.truth["needles"])
