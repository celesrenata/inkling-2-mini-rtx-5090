"""Registry of test modules. Each exposes NAME, build(ctx, seed, n, counter) -> [Case] and
score(case, response) -> {"items": [{"item_id", "score", "metrics"}]}."""
from __future__ import annotations
from . import contradiction, crossfile, needle, retention
from .common import Case

REGISTRY = {m.NAME: m for m in (needle, crossfile, contradiction, retention)}


def get(name: str):
    return REGISTRY[name]
