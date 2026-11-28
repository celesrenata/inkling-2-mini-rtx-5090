"""Deterministic seed derivation: sha256 of 'base|test|ctx|idx'."""
from __future__ import annotations

import hashlib
import random


def derive(base: int, test: str, ctx: int, idx: int) -> int:
    """A 64-bit seed that depends only on (base, test, ctx, idx)."""
    h = hashlib.sha256(f"{base}|{test}|{ctx}|{idx}".encode()).digest()
    return int.from_bytes(h[:8], "big")


def rng(base: int, test: str, ctx: int, idx: int) -> random.Random:
    return random.Random(derive(base, test, ctx, idx))
