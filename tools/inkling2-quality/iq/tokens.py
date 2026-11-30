"""Token counting. Exact mode uses Basalt's tools/tokenizer.py built from the pack's tokenizer sections
(reads the .basalt file only, CPU, needs the `regex` module). Approximate mode is chars/3.4 and is flagged."""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

CHARS_PER_TOKEN = 3.4


class TokenizerUnavailable(Exception):
    pass


class TokenCounter:
    def __init__(self, tokenizer=None, reason: str = "", chars_per_token: float = CHARS_PER_TOKEN):
        self._tok = tokenizer
        self.approx = tokenizer is None
        self.reason = reason
        self.chars_per_token = chars_per_token
        self._ids: dict[str, list[int]] = {}

    @classmethod
    def approximate(cls, reason: str = "approximate requested", chars_per_token: float = CHARS_PER_TOKEN):
        return cls(None, reason, chars_per_token)

    @classmethod
    def exact(cls, basalt_root: str, model: str) -> "TokenCounter":
        try:
            import regex  # noqa: F401
        except ImportError as e:
            raise TokenizerUnavailable("python module `regex` missing: " + str(e))
        root = Path(basalt_root)
        for p in (root / "tools", root):
            if str(p) not in sys.path:
                sys.path.insert(0, str(p))
        try:
            import tokenizer as ST
            from serve.engine import modelfile
            files = modelfile.tokenizer_files(modelfile.ModelFile(model))
        except Exception as e:
            raise TokenizerUnavailable(f"cannot build tokenizer from {model} with {basalt_root}: {e!r}")
        vocab = json.loads(files["vocab.json"].decode("utf-8"))
        tokens = [None] * len(vocab)
        for t, i in vocab.items():
            tokens[i] = t
        merges = files["merges.txt"].decode("utf-8").split("\n")
        types = json.loads(files["token_type.json"])
        pre = "qwen35"
        if "tokenizer.json" in files:
            pre = json.loads(files["tokenizer.json"].decode("utf-8")).get("pre", "qwen35")
        return cls(ST.Tokenizer(tokens, merges, types, pre=pre))

    @classmethod
    def remote(cls, base_url: str) -> "TokenCounter":
        """Counts with a server's own tokenizer: POST {base_url}/tokenize {"prompt": text} -> {"tokens": [...]}."""
        import urllib.request
        base = base_url.rstrip("/")

        class _Remote:
            def encode(self, text: str) -> list[int]:
                last = None
                for field in ("prompt", "content"):   # vLLM-style servers take `prompt`, Basalt's serve takes `content`
                    req = urllib.request.Request(base + "/tokenize", data=json.dumps({field: text}).encode(),
                                                 headers={"Content-Type": "application/json"}, method="POST")
                    try:
                        with urllib.request.urlopen(req, timeout=300) as r:
                            return json.loads(r.read().decode("utf-8"))["tokens"]
                    except Exception as e:
                        last = e
                raise TokenizerUnavailable(f"remote tokenizer {base}/tokenize failed: {last!r}")
        c = cls(_Remote(), "remote:" + base)
        c.remote_url = base
        return c

    @classmethod
    def create(cls, basalt_root: str | None, model: str | None, allow_approx: bool = True) -> "TokenCounter":
        if basalt_root and model:
            try:
                return cls.exact(basalt_root, model)
            except TokenizerUnavailable as e:
                if not allow_approx:
                    raise
                return cls.approximate(str(e))
        if not allow_approx:
            raise TokenizerUnavailable("--basalt-root and --model are required for exact counting")
        return cls.approximate("no --basalt-root/--model given")

    def encode(self, text: str) -> list[int]:
        if self._tok is None:
            raise TokenizerUnavailable("approximate counter has no ids")
        key = hashlib.sha256(text.encode()).hexdigest()
        if key not in self._ids:
            self._ids[key] = self._tok.encode(text)
        return self._ids[key]

    def count(self, text: str) -> int:
        if self._tok is None:
            return math.ceil(len(text) / self.chars_per_token)
        return len(self.encode(text))

    def info(self) -> dict:
        return {"approx": self.approx, "chars_per_token": self.chars_per_token if self.approx else None,
                "reason": self.reason}
