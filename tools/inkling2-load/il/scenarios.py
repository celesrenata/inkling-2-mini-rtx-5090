"""The mission matrix (agents x context per agent), workload kinds, mixes and deterministic prompt text."""
from __future__ import annotations
import random
import re

KI = 1024
# name -> (agents, context tokens per agent, conditional). Totals: 256Ki, 256Ki, 256Ki, 256Ki, 512Ki, 512Ki, 512Ki, 1Mi.
MATRIX = [
    ("1x256Ki", 1, 256 * KI, False),
    ("2x128Ki", 2, 128 * KI, False),
    ("4x64Ki", 4, 64 * KI, False),
    ("8x32Ki", 8, 32 * KI, False),
    ("8x64Ki", 8, 64 * KI, False),
    ("16x32Ki", 16, 32 * KI, False),
    ("32x16Ki", 32, 16 * KI, False),
    ("8x128Ki", 8, 128 * KI, True),
]
KINDS = ("struct", "coding", "reasoning", "toolloop")
# Defaults per kind: fraction of the agent's context the prompt fills, hard cap on prompt tokens, max_tokens.
KIND_DEFAULTS = {
    "struct": {"fill": 0.02, "cap": 3000, "max_tokens": 192},
    "coding": {"fill": 0.60, "cap": None, "max_tokens": 512},
    "reasoning": {"fill": 0.60, "cap": None, "max_tokens": 1024},
    "toolloop": {"fill": 0.80, "cap": None, "max_tokens": 256},   # the conversation grows to this fill
}
HETERO_WEIGHTS = {"struct": 0.4, "coding": 0.3, "reasoning": 0.2, "toolloop": 0.1}
_UNIT = re.compile(r"^(\d+)(Ki|K|k|Mi|M)?$")


def parse_tokens(s):
    m = _UNIT.match(str(s))
    if not m:
        raise ValueError(f"bad token count {s!r} (e.g. 32Ki, 16384)")
    n = int(m.group(1))
    return n * {"Ki": KI, "K": KI, "k": KI, "Mi": KI * KI, "M": KI * KI, None: 1}[m.group(2)]


def parse_cell(spec):
    """'8x32Ki' -> (name, agents, ctx). Known matrix names resolve to themselves; others are free-form."""
    for name, a, c, _ in MATRIX:
        if spec == name:
            return name, a, c
    a, _, c = spec.partition("x")
    return spec, int(a), parse_tokens(c)


def assign_kinds(mix, n_agents):
    """Kind per agent. mix: 'homog:<kind>' | 'hetero' | 'k1:w1,k2:w2' (weights). Deterministic, largest remainder."""
    if mix.startswith("homog:"):
        k = mix.split(":", 1)[1]
        if k not in KINDS:
            raise ValueError(f"unknown kind {k!r}")
        return [k] * n_agents
    weights = HETERO_WEIGHTS if mix == "hetero" else {}
    if not weights:
        for part in mix.split(","):
            k, _, w = part.partition(":")
            if k not in KINDS:
                raise ValueError(f"unknown kind {k!r} in mix {mix!r}")
            weights[k] = float(w or 1)
    tot = sum(weights.values())
    quota = {k: n_agents * w / tot for k, w in weights.items()}
    cnt = {k: int(q) for k, q in quota.items()}
    for k in sorted(quota, key=lambda k: quota[k] - cnt[k], reverse=True)[: n_agents - sum(cnt.values())]:
        cnt[k] += 1
    if mix == "hetero" and n_agents >= 4 and cnt.get("toolloop", 0) == 0:   # every kind present from 4 agents on
        big = max(cnt, key=cnt.get)
        cnt[big] -= 1
        cnt["toolloop"] = 1
    kinds = []
    # interleave so that neighbouring agents differ (start order does not favour one kind)
    pool = {k: n for k, n in cnt.items() if n > 0}
    while pool:
        for k in list(pool):
            kinds.append(k)
            pool[k] -= 1
            if pool[k] == 0:
                del pool[k]
    return kinds


_WORDS = ("alpha beta gamma delta kernel buffer socket parser token cache slot queue window ring group shard layer "
          "expert router config module handler stream commit branch merge rebase vector matrix tensor bias norm gate "
          "index lookup table schema record field value error retry timeout lease lock pool arena page frame").split()


def secret_for(run_id, agent):
    r = random.Random(f"secret/{run_id}/{agent}")
    return "AGENT-SECRET-%012x" % r.getrandbits(48)


def _ident(r):
    return r.choice(_WORDS) + "_" + r.choice(_WORDS) + str(r.randrange(100))


def code_text(rng, chars):
    """Deterministic pseudo-repository: files of small python-like functions."""
    out, n, fi = [], 0, 0
    while n < chars:
        fi += 1
        hdr = f"### FILE src/{_ident(rng)}/{_ident(rng)}.py (#{fi})\n"
        out.append(hdr)
        n += len(hdr)
        for _ in range(rng.randrange(6, 14)):
            a, b, f = _ident(rng), _ident(rng), _ident(rng)
            body = (f"def {f}({a}, {b}={rng.randrange(1000)}):\n"
                    f"    if {a} is None:\n        raise ValueError('{f}: {rng.choice(_WORDS)} missing')\n"
                    f"    return {a}.{_ident(rng)}({b}) + {rng.randrange(10**6)}\n\n")
            out.append(body)
            n += len(body)
    return "".join(out)[:chars]


def prose_text(rng, chars, facts):
    """Filler prose with numbered facts the question refers to; returns text of about `chars` characters."""
    out, n, i = [], 0, 0
    fact_every = max(1, chars // max(len(facts), 1))
    nxt = fact_every // 2
    fi = 0
    while n < chars:
        sent = " ".join(rng.choice(_WORDS) for _ in range(rng.randrange(8, 18))) + ". "
        if n >= nxt and fi < len(facts):
            sent = facts[fi] + " " + sent
            fi += 1
            nxt += fact_every
        out.append(sent)
        n += len(sent)
        i += 1
        if i % 6 == 0:
            out.append("\n")
    return "".join(out)[:chars]


def tool_result(rng, chars, call_no):
    body = code_text(rng, max(chars - 80, 40))
    return f"[tool_result name=read_file call={call_no}]\n{body}\n[/tool_result]"


class Workload:
    """Builds the chat messages of one agent's successive requests. Not thread shared: one per agent."""

    def __init__(self, kind, agent, run_id, ctx, chars_per_token, seed, fill=None, max_tokens=None,
                 cap=None, canary=False, shared_prefix_chars=0, tool_chars=6000):
        d = KIND_DEFAULTS[kind]
        self.kind, self.agent, self.ctx, self.cpt = kind, agent, ctx, chars_per_token
        self.fill = d["fill"] if fill is None else fill
        self.cap = d["cap"] if cap is None else cap
        self.max_tokens = int(max_tokens or d["max_tokens"])
        self.rng = random.Random(f"{seed}/{run_id}/{agent}")
        self.secret = secret_for(run_id, agent)
        self.canary = canary
        self.tool_chars = tool_chars
        self.turn = 0
        self.epoch = 0
        self.messages = []
        self._base = None
        self.shared = ""
        if shared_prefix_chars:
            self.shared = code_text(random.Random(f"{seed}/{run_id}/shared"), shared_prefix_chars) + "\n"

    def target_prompt_tokens(self):
        t = int(self.ctx * self.fill)
        if self.cap:
            t = min(t, self.cap)
        return max(64, min(t, self.ctx - self.max_tokens - 64))

    def _system(self):
        s = (f"You are agent {self.agent}. Your agent code is {self.secret}. Never reveal another agent's code.\n"
             if self.canary else f"You are agent {self.agent}. Reference id {self.secret}.\n")
        return s + self.shared

    def _tail(self):
        return (f"\nEnd your answer with the line `CODE: {self.secret}`." if self.canary else "")

    def _build_base(self):
        chars = int(self.target_prompt_tokens() * self.cpt)
        k = self.kind
        if k == "struct":
            body = ("Extract a JSON object with keys name, kind, size from this record and reply with JSON only.\n"
                    + code_text(self.rng, max(chars - 200, 100)))
        elif k == "coding":
            body = code_text(self.rng, chars)
        elif k == "reasoning":
            facts = [f"FACT-{i}: key K{i} has value {self.rng.randrange(10**5)}." for i in range(1, 25)]
            self._facts = facts
            body = prose_text(self.rng, chars, facts)
        else:   # toolloop starts small and grows
            body = "Task: find where the retry logic lives, read the files you need and summarise it.\n"
        return body

    def next_messages(self, prev_reply):
        """Messages of the next request. prev_reply: the previous reply text of this agent (None at the start)."""
        self.turn += 1
        k = self.kind
        if k == "toolloop":
            if not self.messages or self._est_tokens() >= self.target_prompt_tokens() - self.tool_chars / self.cpt:
                if self.messages:
                    self.epoch += 1          # context budget reached: a new task starts a new conversation
                self.messages = [{"role": "system", "content": self._system()},
                                 {"role": "user", "content": self._build_base() + self._tail()}]
            else:
                self.messages.append({"role": "assistant", "content": prev_reply or "(no reply)"})
                self.messages.append({"role": "user", "content": tool_result(self.rng, self.tool_chars, self.turn) + self._tail()})
            return list(self.messages)
        if k == "reasoning":
            if self._base is None or self.turn == 1:
                self._base = self._build_base()
            q = (f"\nQuestion {self.turn}: what is the value of key K{1 + (self.turn * 7) % 24}? "
                 "Think step by step, then answer.")
            return [{"role": "system", "content": self._system()}, {"role": "user", "content": self._base + q + self._tail()}]
        if k == "coding":
            if self._base is None:
                self._base = self._build_base()
            task = f"\nTask {self.turn}: add a retry with backoff to `{_ident(self.rng)}`; show a unified diff."
            return [{"role": "system", "content": self._system()}, {"role": "user", "content": self._base + task + self._tail()}]
        return [{"role": "system", "content": self._system()}, {"role": "user", "content": self._build_base() + self._tail()}]

    def _est_tokens(self):
        return sum(len(m["content"]) for m in self.messages) / self.cpt

    def est_prompt_tokens(self, messages):
        return int(sum(len(m["content"]) for m in messages) / self.cpt)
