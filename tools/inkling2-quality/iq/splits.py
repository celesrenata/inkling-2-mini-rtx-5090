"""Fixture splits for the Phase II qualification protocol: seed ranges, the code-edit task partition and the
holdout-once ledger. The splits are seed-disjoint and (code-edit) function-disjoint. They are NOT repository-disjoint
for the v1/v2 code-edit pool (basalt, qwen). The click variant (iq/codeedit_click.py, pallets/click 8.5.1) is a third
repository, split by the same task-id bucket."""
from __future__ import annotations
import hashlib
import json
import os
import time
from . import power

SPLITS = {
    "development": {"seeds": tuple(range(100, 200)), "bucket": (0,)},
    "regression": {"seeds": (1234,), "bucket": None},  # the seed of every archived result; all code-edit tasks
    "qualification": {"seeds": tuple(range(2000, 2010)), "bucket": (1, 2)},
    "holdout": {"seeds": tuple(range(9000, 9005)), "bucket": (3,)},
}
BUCKETS = 4
DEFAULT_LEDGER = os.path.join(power.RESULTS, "holdout-ledger.json")


class SplitError(Exception):
    pass


def _split(name: str) -> dict:
    if name not in SPLITS:
        raise SplitError(f"unknown split {name!r}; splits: {', '.join(SPLITS)}")
    return SPLITS[name]


def seeds(split: str) -> tuple:
    return _split(split)["seeds"]


def check_seed(split: str, seed: int) -> None:
    if seed not in seeds(split):
        s = seeds(split)
        raise SplitError(f"seed {seed} is not in split {split!r} (seeds {s[0]}-{s[-1]}, {len(s)} seeds)")


def bucket(task_id: str) -> int:
    return int(hashlib.sha256(task_id.encode()).hexdigest()[:8], 16) % BUCKETS


def task_ids(split: str, variant: str = "v2") -> list | None:
    """Code-edit task ids of the split; None (no filter) for regression."""
    from .tests import codeedit
    want = _split(split)["bucket"]
    if want is None:
        return None
    return sorted(t["id"] for t in codeedit.load_tasks(variant) if bucket(t["id"]) in want)


def _read(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return json.load(f)


def register_holdout(path: str, label: str, signature: str) -> None:
    """Append {label, signature, utc} to the ledger; a label already present raises SplitError (holdout runs once)."""
    rows = _read(path)
    for r in rows:
        if r["label"] == label:
            raise SplitError(f"holdout label {label!r} is already in {path} (registered {r['utc']}); "
                             "the holdout split runs once per label")
    rows.append({"label": label, "signature": signature, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        json.dump(rows, f, indent=1)
