"""Vendored MIT corpus: manifest loading, sha256 verification, deterministic ordering, filler assembly."""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parent.parent / "corpus"


class CorpusError(Exception):
    pass


@dataclass(frozen=True)
class CorpusFile:
    repo: str
    rev: str
    path: str
    license: str
    sha256: str
    bytes: int
    file: str

    @property
    def key(self) -> str:
        return f"{self.repo}/{self.path}"


class Corpus:
    def __init__(self, root: Path | str = CORPUS_DIR):
        self.root = Path(root)
        m = json.loads((self.root / "MANIFEST.json").read_text())
        self.manifest = m
        self.files = [CorpusFile(**{k: f[k] for k in CorpusFile.__dataclass_fields__}) for f in m["files"]]
        self.files.sort(key=lambda f: (f.repo, f.path))
        # Repositories marked "default_filler": false (e.g. click, added after the full2/full3 baselines) are used
        # only when a caller names them, so the default filler, and every existing prompt hash, stays unchanged.
        self.default_repos = frozenset(r for r, v in m["repos"].items() if v.get("default_filler", True))
        self._text: dict[str, str] = {}

    def read(self, f: CorpusFile) -> str:
        """File text; the sha256 is checked on first load."""
        if f.key not in self._text:
            data = (self.root / f.file).read_bytes()
            if hashlib.sha256(data).hexdigest() != f.sha256 or len(data) != f.bytes:
                raise CorpusError(f"{f.key}: sha256/size differs from MANIFEST.json")
            self._text[f.key] = data.decode("utf-8")
        return self._text[f.key]

    def verify(self) -> int:
        for f in self.files:
            self.read(f)
        total = sum(f.bytes for f in self.files)
        if total != self.manifest["total_bytes"] or total > self.manifest["cap_bytes"]:
            raise CorpusError("total size differs from manifest or exceeds the cap")
        return len(self.files)

    def ordered(self, rng: random.Random, exclude=(), min_bytes: int = 400, repos=None) -> list[CorpusFile]:
        """All usable files of `repos` (default: the default-filler repositories) in a seeded shuffle of the sorted
        list (deterministic)."""
        ex = set(exclude)
        use = self.default_repos if repos is None else frozenset(repos)
        fl = [f for f in self.files if f.repo in use and f.key not in ex and f.bytes >= min_bytes]
        rng.shuffle(fl)
        return fl

    def filler(self, counter, tokens: int, rng: random.Random, exclude=(), repos=None) -> tuple[str, list[str]]:
        """Concatenate files, each under a `# file: path` header, until `tokens` is reached; the last file is cut
        at a line boundary. When the corpus runs out the files are cycled under distinct seeded header paths.
        Returns (text, [header paths used])."""
        parts, used, have, cycle = [], [], 0, 0
        while have < tokens:
            order = self.ordered(rng, exclude, repos=repos)
            if not order:
                raise CorpusError("no usable corpus files")
            for f in order:
                path = f.path if cycle == 0 else _cycled(f.path, rng)
                head = f"# file: {path}\n"
                body = self.read(f)
                n = counter.count(head + body)
                if have + n > tokens:
                    body = _cut(head, body, tokens - have, counter)
                    n = counter.count(head + body) if body else 0
                    if not body:  # nothing more fits
                        return "".join(parts), used
                if body:
                    parts.append(head + body + ("" if body.endswith("\n") else "\n") + "\n")
                    used.append(path)
                    have += n
                if have >= tokens:
                    break
            cycle += 1
        return "".join(parts), used


def _cycled(path: str, rng: random.Random) -> str:
    stem, dot, ext = path.rpartition(".")
    return f"{stem}_{rng.getrandbits(24):06x}{dot}{ext}"


def _cut(head: str, body: str, budget: int, counter) -> str:
    """Longest line-prefix of body whose tokens (with head) fit in budget (binary search on line count)."""
    lines = body.splitlines(keepends=True)
    lo, hi = 0, len(lines)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if counter.count(head + "".join(lines[:mid])) <= budget:
            lo = mid
        else:
            hi = mid - 1
    return "".join(lines[:lo])
