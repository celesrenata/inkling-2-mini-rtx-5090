"""Profiles, test metadata and time estimates (estimates only; nothing here was measured on this harness)."""
from __future__ import annotations

K = 1024
CTX_LABELS = {"32K": 32 * K, "64K": 64 * K, "128K": 128 * K, "256K": 256 * K, "500K": 500_000}
MANDATORY_ACC = ("needle", "crossfile", "contradiction", "toolcall", "codeedit")  # G1 pool
MANDATORY = MANDATORY_ACC + ("kld",)
OPTIONAL = ("retention",)
ALL_TESTS = ("needle", "crossfile", "contradiction", "retention", "toolcall", "codeedit", "kld")

PREFILL_TOK_S = 4000.0
DECODE_TOK_S = 150.0
ANSWER_TOKENS = 1000
OVERHEAD_S = 5.0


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
