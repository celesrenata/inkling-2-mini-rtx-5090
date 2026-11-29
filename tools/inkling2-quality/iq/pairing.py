"""Cross-model pairing key. Two models size the same filler with their own tokenizers, so needle depths and the
toolcall source text differ between them even for the same seed and case id. `semantic_key` hashes the truth with
those layout-dependent fields removed, so equal keys mean the same task."""
from __future__ import annotations
import copy
import hashlib
import json
NEEDLE_LAYOUT_FIELDS = ("depth", "distractor_depth")
def semantic_key(test: str, truth: dict) -> str:
    t = copy.deepcopy(truth)
    if test == "needle":
        for nd in t.get("needles", []):
            for k in NEEDLE_LAYOUT_FIELDS:
                nd.pop(k, None)
    elif test == "toolcall":
        t.pop("source", None)
    return hashlib.sha256(json.dumps(t, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
