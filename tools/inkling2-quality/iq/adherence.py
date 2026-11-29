"""Instruction adherence (gate A): did the stored reply follow the output-format instruction of its prompt?
`adherent(test, item, cluster_size)` reads the stored `answer` (and `metrics`) of a results.json item and returns
True / False, or None when the test has no adherence rule. It never looks at correctness."""
from __future__ import annotations
import json
import re
_NEEDLE_LINE = re.compile(r"^[^:\n]+:\s*\S+$")
_PY_BLOCK = re.compile(r"```python[ \t]*\r?\n.*?```", re.S)
CROSSFILE_MAX_CHARS = 200
def _needle(text: str, cluster_size: int) -> bool:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return len(lines) == cluster_size and all(_NEEDLE_LINE.match(ln) for ln in lines)
def _crossfile(text: str) -> bool:
    t = text.strip()
    return bool(t) and "\n" not in t and len(t) <= CROSSFILE_MAX_CHARS
def _contradiction(text: str) -> bool:
    try:
        obj = json.loads(text.strip())
    except ValueError:
        return False
    return isinstance(obj, dict) and list(obj) == ["conflicts"]
def _codeedit(text: str, edits: int) -> bool:
    blocks = _PY_BLOCK.findall(text)
    return len(blocks) == edits and not _PY_BLOCK.sub("", text).strip()
def _toolcall(text: str) -> bool:
    """A reply with no text stores its tool_calls as JSON (runner._answer_text); any text reply is not adherent."""
    try:
        calls = json.loads(text)
    except ValueError:
        return False
    return isinstance(calls, list) and len(calls) == 1
def adherent(test: str, item: dict, cluster_size: int) -> bool | None:
    """cluster_size: number of items that share this reply's cluster (the needle count per prompt)."""
    text = item.get("answer")
    if text is None or test == "retention":
        return None
    if test == "needle":
        return _needle(text, cluster_size)
    if test == "crossfile":
        return _crossfile(text)
    if test == "contradiction":
        return _contradiction(text)
    if test == "codeedit":
        return _codeedit(text, int((item.get("metrics") or {}).get("edits", 1)))
    if test == "toolcall":
        return _toolcall(text)
    return None
