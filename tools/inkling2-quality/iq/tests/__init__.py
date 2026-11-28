"""Registry of test modules. Each exposes NAME, build(ctx, seed, n, counter) -> [Case] and
score(case, response) -> {"items": [{"item_id", "score", "metrics"}]}."""
from __future__ import annotations
from . import codeedit, contradiction, crossfile, needle, retention, toolcall
from .common import Case

REGISTRY = {m.NAME: m for m in (needle, crossfile, contradiction, retention, toolcall, codeedit)}


def get(name: str):
    return REGISTRY[name]
# Test 7 (iq.tests.kld) drives the raw engine, not the chat API, so it is not in REGISTRY.
