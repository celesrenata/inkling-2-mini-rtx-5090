"""Raw engine score path: `BIN --serve ... --ppl-out ROWS`; send `GEN 1 score=FIRST score_top=K ids`."""
from __future__ import annotations

import os
import queue
import re
import subprocess
import threading
import time
from dataclasses import dataclass

MAX_TOP = 256
N_VOCAB = 200_058


class EngineError(Exception):
    pass


@dataclass
class Row:
    pos: int
    target: int
    lp_target: float
    lse: float
    top: dict  # id -> logprob


def parse_rows(text: str) -> list[Row]:
    """Text rows `pos target lp_target lse id:lp id:lp ...` (score_top=K >= 1)."""
    rows = []
    for line in text.splitlines():
        w = line.split()
        if not w:
            continue
        if len(w) < 4:
            raise ValueError(f"short score row: {line[:80]!r}")
        top = {}
        for x in w[4:]:
            i, _, lp = x.partition(":")
            top[int(i)] = float(lp)
        rows.append(Row(int(w[0]), int(w[1]), float(w[2]), float(w[3]), top))
    return rows


def pos_shift(rows: list[Row], tokens: list[int]) -> int:
    """Detect, on the first row, whether `pos` is the source position (target == tokens[pos+1], shift 1) or the
    target index (target == tokens[pos], shift 0), as score.py load_basalt does. Raises if neither fits."""
    if not rows:
        raise ValueError("no rows")
    r = rows[0]
    if r.pos + 1 < len(tokens) and tokens[r.pos + 1] == r.target:
        return 1
    if tokens[r.pos] == r.target:
        return 0
    raise ValueError("cannot align engine pos/target with the stream tokens")


KV_POOL_RE = re.compile(r"KV pool: ([0-9.]+) (MiB|GiB), (\d+) positions across the (\d+) slots?"
                        r"(?:.*?one slot can reach (\d+))?")
def parse_kv_pool(log_text: str) -> dict | None:
    """The engine start log's `KV pool` line: {"mib", "positions", "slots", "slot_reach"}, or None when absent.
    The pool is sized from the VRAM left after the weights, so it can be far below --max-context."""
    for line in log_text.splitlines():
        m = KV_POOL_RE.search(line)
        if m:
            mib = float(m.group(1)) * (1024 if m.group(2) == "GiB" else 1)
            return {"mib": mib, "positions": int(m.group(3)), "slots": int(m.group(4)),
                    "slot_reach": int(m.group(5)) if m.group(5) else int(m.group(3))}
    return None
def check_stream(ids: list[int], first: int) -> None:
    """Limits from ppl_gate.hpp: ids < n_vocab, FIRST < n-2."""
    if any(i < 0 or i >= N_VOCAB for i in ids):
        raise ValueError("stream id out of range (must be < n_vocab=%d)" % N_VOCAB)
    if not 0 <= first < len(ids) - 2:
        raise ValueError("FIRST must satisfy 0 <= FIRST < n-2")


def engine_command(engine_bin: str, model: str, max_context: int, kv: str, rows_path: str,
                   engine_args: list[str], gpu: str = "0") -> list[str]:
    return [engine_bin, "--serve", "--model", model, "--gpu", gpu, "--max-context", str(max_context), "--kv", kv,
            "--ppl-out", rows_path, *engine_args]


class EngineScorer:
    def __init__(self, *, engine_bin: str, model: str, max_context: int, kv: str, rows_path: str,
                 engine_args: list[str] | None = None, log_path: str | None = None, gpu: str = "0",
                 env: dict | None = None):
        self.env = env  # extra environment words (BASALT_NVFP4_WRITER, ...) on top of the parent's
        self.cmd = engine_command(engine_bin, model, max_context, kv, rows_path, engine_args or [], gpu)
        self.rows_path = rows_path
        self.log_path = log_path
        self.proc: subprocess.Popen | None = None
        self._q: queue.Queue = queue.Queue()
        self._prev = 0
        self._log = subprocess.DEVNULL
        self.last_message: str | None = None  # the engine's ERR line of the last refused score request

    def kv_pool(self) -> dict | None:
        """KV pool size from the engine's start log (None without a log file or without the line)."""
        if not self.log_path or not os.path.exists(self.log_path):
            return None
        with open(self.log_path, "r", errors="replace") as f:
            return parse_kv_pool(f.read())
    def _pump(self) -> None:
        for line in self.proc.stdout:
            self._q.put(line)
        self._q.put(None)

    def _wait_line(self, prefixes: tuple[str, ...], timeout: float) -> str:
        end = time.time() + timeout
        while True:
            left = end - time.time()
            if left <= 0:
                raise EngineError(f"timeout waiting for {prefixes}")
            try:
                line = self._q.get(timeout=left)
            except queue.Empty:
                raise EngineError(f"timeout waiting for {prefixes}")
            if line is None:
                raise EngineError("engine exited; see " + str(self.log_path))
            if line.startswith(prefixes):
                return line.strip()

    def start(self, timeout: float = 900.0) -> None:
        if os.path.exists(self.rows_path):
            os.remove(self.rows_path)
        log = open(self.log_path, "wb") if self.log_path else subprocess.DEVNULL
        self._log = log
        env = {**os.environ, **self.env} if self.env else None
        self.proc = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True,
                                     bufsize=1, env=env)
        threading.Thread(target=self._pump, daemon=True).start()
        self._wait_line(("READY",), timeout)

    def score(self, ids: list[int], first: int, top: int = MAX_TOP, timeout: float = 3600.0) -> tuple[str, str]:
        """Score one stream. Returns (status, rows_text): status 'ok' or 'capacity_refused' (an ERR line) with
        the ERR text in rows_text. The shared rows file is split by byte offset."""
        if not 1 <= top <= MAX_TOP:
            raise ValueError("score_top must be 1..256 (score_top=0 writes huge binary rows)")
        check_stream(ids, first)
        self.proc.stdin.write(f"GEN 1 score={first} score_top={top} {','.join(map(str, ids))}\n")
        self.proc.stdin.flush()
        line = self._wait_line(("DONE", "ERR"), timeout)
        self.last_message = None
        if line.startswith("ERR"):
            self.last_message = line
            return "capacity_refused", line
        size = os.path.getsize(self.rows_path) if os.path.exists(self.rows_path) else 0
        with open(self.rows_path, "rb") as f:
            f.seek(self._prev)
            chunk = f.read(size - self._prev)
        self._prev = size
        return "ok", chunk.decode("utf-8")

    def score_full(self, ids: list[int], first: int, n_vocab: int | None = None, timeout: float = 7200.0) -> tuple[str, dict | str]:
        """Score one stream with whole binary rows (score_top 0): int64 pos, int32 target, n_vocab float32 log
        probabilities per row (12 + 4 * n_vocab bytes). Nothing is read into memory: returns ("ok", {"offset",
        "nbytes", "n_rows", "row_bytes"}), the byte range this request appended to the shared rows file, or
        ("capacity_refused", ERR line). The range is checked against the expected row count."""
        n_vocab = N_VOCAB if n_vocab is None else n_vocab
        check_stream(ids, first)
        self.proc.stdin.write(f"GEN 1 score={first} score_top=0 {','.join(map(str, ids))}\n")
        self.proc.stdin.flush()
        line = self._wait_line(("DONE", "ERR"), timeout)
        self.last_message = None
        if line.startswith("ERR"):
            self.last_message = line
            return "capacity_refused", line
        row_bytes = 12 + 4 * n_vocab
        n_rows, start = len(ids) - 1 - first, self._prev
        end = time.time() + 30.0  # the engine's stdio buffer may flush a moment after DONE
        while True:
            size = os.path.getsize(self.rows_path) if os.path.exists(self.rows_path) else 0
            if size - start >= n_rows * row_bytes or time.time() > end:
                break
            time.sleep(0.2)
        if size - start != n_rows * row_bytes:
            raise EngineError(f"binary rows: {size - start} bytes written, expected {n_rows} x {row_bytes}")
        self._prev = size
        return "ok", {"offset": start, "nbytes": size - start, "n_rows": n_rows, "row_bytes": row_bytes}
    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.write("QUIT\n")
                self.proc.stdin.flush()
                self.proc.wait(timeout=60)
            except (OSError, subprocess.TimeoutExpired):
                self.proc.kill()
                self.proc.wait()
        if self.proc:
            if self._log is not subprocess.DEVNULL:
                self._log.close()
            for f in (self.proc.stdin, self.proc.stdout):
                try:
                    f.close()
                except OSError:
                    pass
