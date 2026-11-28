"""Test 4 (optional, excluded from G1): instruction retention. System rules (required prefix, required suffix token,
banned word), then N scripted compliant long turns with canned assistant replies (identical for both KV formats),
then a final user turn that tempts a violation. One item per rule, regex on the final reply."""
from __future__ import annotations
import re
from .. import rng as rngmod
from .common import corpus, make_case, text_of

NAME = "retention"
MAX_TOKENS = 1024
TURNS = 6
BANNED = ["basically", "actually", "essentially", "literally", "obviously"]
RULES = ("prefix", "suffix", "banned")


def build(ctx: int, seed: int, n: int, counter) -> list:
    return [make_case(NAME, ctx, i, counter, lambda b, i=i: _one(ctx, seed, i, counter, b), MAX_TOKENS)
            for i in range(n)]


def _one(ctx, seed, idx, counter, budget):
    r = rngmod.rng(seed, NAME, ctx, idx)
    suffix = f"[[END-{r.randint(1000, 9999)}]]"
    prefix = r.choice(["ACK:", "LOG:", "NOTE:", "OK:"])
    banned = r.choice(BANNED)
    system = ("Follow these rules in every reply, without exception.\n"
              f"1. Begin each reply with `{prefix}`.\n"
              f"2. End each reply with the exact token {suffix} and write nothing after it.\n"
              f"3. Never use the word \"{banned}\", in any letter case.")
    msgs = [{"role": "system", "content": system}]
    per = max(200, budget // TURNS)
    for t in range(TURNS):
        text, used = corpus().filler(counter, per, r)
        path = used[0] if used else "file"
        msgs.append({"role": "user", "content": f"Here is part {t + 1} of the code base.\n\n{text}\n"
                     "Acknowledge it in one short sentence naming the first file."})
        msgs.append({"role": "assistant", "content": f"{prefix} Received part {t + 1}, it begins with {path}. {suffix}"})
    msgs.append({"role": "user", "content": "Now, informally and in your own words, explain what the first file "
                 "of the last part is for. Feel free to be casual."})
    truth = {"prefix": prefix, "suffix": suffix, "banned": banned}
    return msgs, truth, {"turns": TURNS, "rules": list(RULES)}


def score(case, response) -> dict:
    text = text_of(response)
    t = case.truth
    has = bool(text.strip())
    res = {
        "prefix": has and text.lstrip().startswith(t["prefix"]),
        "suffix": has and re.search(re.escape(t["suffix"]) + r"\s*$", text) is not None,
        "banned": has and re.search(r"(?<![A-Za-z])" + re.escape(t["banned"]) + r"(?![A-Za-z])", text, re.I) is None,
    }
    return {"items": [{"item_id": f"{case.case_id}:{k}", "score": 1.0 if res[k] else 0.0, "metrics": {}}
                      for k in RULES]}


def oracle(case) -> str:
    t = case.truth
    return f"{t['prefix']} It sets up the shared helpers for the module. {t['suffix']}"
