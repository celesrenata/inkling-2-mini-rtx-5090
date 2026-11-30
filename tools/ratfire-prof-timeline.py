#!/usr/bin/env python3
"""Kernel timeline facts from an nsys sqlite export: busy union vs summed kernel time (overlap), streams, idle gaps.

Usage: ratfire-prof-timeline.py c1.sqlite [c4.sqlite ...]"""
import re
import sqlite3
import sys


def analyse(path):
    db = sqlite3.connect(path)
    names = dict(db.execute("select id, value from StringIds"))
    rows = db.execute("select start, end, streamId, shortName, demangledName, gridX*gridY*gridZ from CUPTI_ACTIVITY_KIND_KERNEL order by start").fetchall()
    if not rows:
        print(path, "no kernels")
        return
    t0, t1 = rows[0][0], max(r[1] for r in rows)
    summed = sum(r[1] - r[0] for r in rows)
    busy, cur_s, cur_e = 0, rows[0][0], rows[0][1]
    gaps = []
    for s, e, *_ in rows[1:]:
        if s > cur_e:
            busy += cur_e - cur_s
            gaps.append(s - cur_e)
            cur_s, cur_e = s, e
        else:
            cur_e = max(cur_e, e)
    busy += cur_e - cur_s
    streams = {}
    for s, e, st, *_ in rows:
        streams[st] = streams.get(st, 0) + (e - s)
    small = [g for g in gaps if g < 20_000]          # under 20 us: launch / dependency gaps inside a window
    large = [g for g in gaps if g >= 20_000]         # host-side pauses (scheduling, sampling, HTTP, idle)
    print(f"== {path}: span {(t1 - t0) / 1e9:.2f} s, kernels {len(rows)}, summed {summed / 1e9:.2f} s, busy union {busy / 1e9:.2f} s, "
          f"overlap x{summed / busy:.2f}, busy {100 * busy / (t1 - t0):.0f}% of span")
    print(f"   gaps <20us: {len(small)} totalling {sum(small) / 1e9:.2f} s (mean {sum(small) / max(1, len(small)) / 1e3:.1f} us); "
          f"gaps >=20us: {len(large)} totalling {sum(large) / 1e9:.2f} s")
    for st, t in sorted(streams.items(), key=lambda x: -x[1])[:6]:
        print(f"   stream {st}: {t / 1e9:.2f} s of kernels")
    # kernels per stream by top names
    by = {}
    for s, e, st, sn, dn, g in rows:
        n = re.sub(r"[<(].*", "", names.get(sn, str(sn)))
        by.setdefault((st, n), 0)
        by[(st, n)] += e - s
    minor = [k for k in by if k[0] != max(streams, key=streams.get)]
    for k in sorted(minor, key=lambda k: -by[k])[:8]:
        print(f"   off-main-stream {k[0]} {k[1]}: {by[k] / 1e6:.0f} ms")


for p in sys.argv[1:]:
    analyse(p)
