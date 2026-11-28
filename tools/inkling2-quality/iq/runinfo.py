"""Run metadata: everything needed to reproduce or audit a run. Read-only commands only."""
from __future__ import annotations

import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ENV_KEYS = ("BASALT_NVFP4_READER", "BASALT_PROMPT_ATTN")


def _run(cmd: list[str], cwd: str | None = None, timeout: int = 10) -> str | None:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def repo_rev(path: str | None = None) -> str | None:
    path = path or str(Path(__file__).resolve().parent)
    return _run(["git", "-C", path, "rev-parse", "HEAD"])


def store_path(engine_bin: str | None) -> str | None:
    """The /nix/store/<hash>-name prefix of the resolved engine binary, if it lives in the store."""
    if not engine_bin:
        return None
    m = re.match(r"(/nix/store/[^/]+)", os.path.realpath(engine_bin))
    return m.group(1) if m else None


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def host_info(gpu: bool = True) -> dict:
    """Host facts from read-only commands. nvidia-smi is a query (no CUDA context in this process); it is skipped
    when gpu=False and when the binary is absent."""
    info = {"node": platform.node(), "system": platform.platform(), "python": sys.version.split()[0]}
    if gpu and shutil.which("nvidia-smi"):
        info["gpu"] = _run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"])
    return info


def collect(*, argv: list[str], engine_bin: str | None, model: str | None, kv: str, context, max_context: int | None,
            seed: int, engine_args: list[str], basalt_root: str | None, python: str | None, profile: str,
            prompt_hashes: dict | None = None, token_info: dict | None = None, gpu: bool = True) -> dict:
    env = {k: os.environ.get(k) for k in ENV_KEYS if k in os.environ}
    return {
        "argv": list(argv),
        "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "harness_git_rev": repo_rev(),
        "kv": kv,
        "profile": profile,
        "context": context,
        "max_context": max_context,
        "seed": seed,
        "engine_bin": engine_bin,
        "build_store_path": store_path(engine_bin),
        "model": model,
        "engine_args": list(engine_args),
        "engine_cmdline_serve": [engine_bin, "--serve", "--model", model, "--gpu", "0",
                                 "--max-context", str(max_context), "--kv", kv, *engine_args],
        "env": env,
        "basalt_root": basalt_root,
        "python": python,
        "tokens": token_info or {},
        "host": host_info(gpu),
        "prompt_hashes": prompt_hashes or {},
    }


def signature(info: dict) -> str:
    """Hash of the fields that must match for a resumed run (not time or host)."""
    keys = ("kv", "profile", "context", "max_context", "seed", "engine_bin", "model", "engine_args")
    return sha256_text(repr([info.get(k) for k in keys]))
