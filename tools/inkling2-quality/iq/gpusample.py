"""Summarize an `nvidia-smi --query-gpu=timestamp,power.draw,memory.used,utilization.gpu,clocks.sm
--format=csv,noheader,nounits -lms 1000` log. Pure parsing; nothing here touches a GPU."""
from __future__ import annotations
import csv
import datetime as dt
FIELDS = ("timestamp", "power_w", "mem_mib", "util_pct", "sm_mhz")
def _num(s: str) -> float | None:
    try:
        return float(s.strip())
    except ValueError:  # "[N/A]" and similar
        return None
def read_rows(csv_path: str) -> list[dict]:
    """Rows with epoch seconds (the timestamp is local time as nvidia-smi prints it, read on the same host)."""
    rows = []
    with open(csv_path, newline="") as f:
        for rec in csv.reader(f, skipinitialspace=True):
            if len(rec) < 5:
                continue
            try:
                ts = dt.datetime.strptime(rec[0].strip(), "%Y/%m/%d %H:%M:%S.%f").timestamp()
            except ValueError:
                continue
            rows.append({"t": ts, **{k: _num(v) for k, v in zip(FIELDS[1:], rec[1:5])}})
    return rows
def summarize(csv_path: str, t0: float | None = None, t1: float | None = None) -> dict:
    """Mean/max power (W), trapezoid energy (J) over consecutive samples with power, peak memory (MiB), mean
    utilization (%) for samples with t0 <= t <= t1 (epoch seconds; None = unbounded)."""
    rows = [r for r in read_rows(csv_path) if (t0 is None or r["t"] >= t0) and (t1 is None or r["t"] <= t1)]
    pw = [r for r in rows if r["power_w"] is not None]
    energy = sum((b["t"] - a["t"]) * (a["power_w"] + b["power_w"]) / 2 for a, b in zip(pw, pw[1:]))
    mem = [r["mem_mib"] for r in rows if r["mem_mib"] is not None]
    util = [r["util_pct"] for r in rows if r["util_pct"] is not None]
    return {"samples": len(rows), "seconds": (rows[-1]["t"] - rows[0]["t"]) if len(rows) > 1 else 0.0,
            "mean_power_w": sum(r["power_w"] for r in pw) / len(pw) if pw else None,
            "max_power_w": max((r["power_w"] for r in pw), default=None),
            "energy_j": energy if len(pw) > 1 else None,
            "peak_mem_mib": max(mem) if mem else None,
            "mean_util_pct": sum(util) / len(util) if util else None}
