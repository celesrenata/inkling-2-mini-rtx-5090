"""Shared helpers for the test builders: Case, prompt hashing, token fitting, block insertion."""
from __future__ import annotations
import hashlib
import json
import re
from dataclasses import asdict, dataclass

from .. import corpus as corpus_mod

TOLERANCE = 0.02  # builders must land within +-2% of the target token count
_CORPUS = None


def corpus() -> corpus_mod.Corpus:
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = corpus_mod.Corpus()
    return _CORPUS


@dataclass
class Case:
    test: str
    ctx: int
    case_id: str
    messages: list
    truth: dict
    meta: dict
    prompt_hash: str
    target_tokens: int
    actual_tokens: int
    max_tokens: int
    cluster: str  # cluster id = prompt

    def to_dict(self) -> dict:
        return asdict(self)


def prompt_hash(messages: list) -> str:
    return hashlib.sha256(json.dumps(messages, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def message_tokens(counter, messages: list) -> int:
    return counter.count("\n".join(m["content"] for m in messages))


def make_case(test: str, ctx: int, idx: int, counter, build_fn, max_tokens: int) -> Case:
    """build_fn(filler_budget) -> (messages, truth, meta). The budget is adjusted until the prompt is within
    TOLERANCE of ctx tokens (by `counter`); the result is asserted."""
    budget = ctx
    for _ in range(8):
        messages, truth, meta = build_fn(budget)
        n = message_tokens(counter, messages)
        err = ctx - n
        if abs(err) <= TOLERANCE * ctx * 0.75:
            break
        budget += err
    assert abs(n - ctx) <= TOLERANCE * ctx, f"{test} ctx={ctx} idx={idx}: {n} tokens is outside +-2%"
    meta = dict(meta, approx_tokens=bool(counter.approx))
    cid = f"{test}-{ctx // 1024 if ctx % 1024 == 0 else ctx}-{idx:03d}"
    return Case(test, ctx, cid, messages, truth, meta, prompt_hash(messages), ctx, n, max_tokens, cid)


def insert_blocks(doc: str, blocks: list) -> tuple[str, list]:
    """blocks: [(fraction, text)]. Inserts each text (ending in newline) at the line boundary nearest that
    character fraction of doc.
    Returns (new_doc, [depth of each block as a character fraction of the result])."""
    lines = doc.splitlines(keepends=True)
    n = len(lines)
    cum, acc = [], 0
    for ln in lines:
        cum.append(acc)
        acc += len(ln)
    cum.append(acc)

    def line_at(frac):
        return min(range(n + 1), key=lambda i: abs(cum[i] - frac * acc))

    at = [line_at(b[0]) for b in blocks]
    order = sorted(range(len(blocks)), key=lambda i: (at[i], i))
    out, pos, off, offs = [], 0, 0, [0] * len(blocks)
    for j in order:
        idx = at[j]
        seg = "".join(lines[pos:idx])
        out.append(seg)
        off += len(seg)
        offs[j] = off
        text = blocks[j][1] if blocks[j][1].endswith("\n") else blocks[j][1] + "\n"
        out.append(text)
        off += len(text)
        pos = idx
    rest = "".join(lines[pos:])
    out.append(rest)
    total = off + len(rest)
    return "".join(out), [o / total for o in offs]


def text_of(response) -> str:
    """Answer text from a ChatClient result dict, a raw string or None."""
    if response is None:
        return ""
    if isinstance(response, str):
        return response
    return response.get("content") or ""


def word_re(w: str, flags=re.I) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(w) + r"(?![A-Za-z0-9_])", flags)
