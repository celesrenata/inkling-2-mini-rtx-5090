#!/usr/bin/env python3
"""Effective weight bandwidth of the expert kernels in an nsys sqlite export (RATFIRE Stampede P5).
Bytes an item reads: gate_up ROWS x 1296 B (K 2304 NVFP4), down ROWS x 648 B (K 1152). ROWS from the block size
(NT = 2 x ROWS). Bytes = grid x ROWS x row bytes: re-reads of an expert by several tiles count again (what the kernel
asks the memory system for). Unique bytes need the plan; here the duplication is estimated from the grid against the
smallest grid seen at that composition. usage: xt-bw.py file.sqlite"""
import sqlite3, sys, collections
db = sqlite3.connect(sys.argv[1])
names = dict(db.execute("select id, value from StringIds"))
rows = db.execute("select shortName, end-start, gridX, blockX, registersPerThread, staticSharedMemory+dynamicSharedMemory "
                  "from CUPTI_ACTIVITY_KIND_KERNEL where shortName in (select id from StringIds where value in ('gate_up_kernel','down_kernel'))").fetchall()
agg = collections.defaultdict(lambda: [0, 0, 0, None])
for s, d, gx, bx, reg, sm in rows:
    nm = names[s]; R = bx // 2
    rb = 1296 if nm == "gate_up_kernel" else 648
    key = (nm, bx, sm, reg)
    a = agg[key]; a[0] += 1; a[1] += d; a[2] += gx * R * rb
    a[3] = gx if a[3] is None else a[3]
for (nm, bx, sm, reg), (n, d, b, _) in sorted(agg.items()):
    print(f"{nm:15s} block {bx:3d} smem {sm/1024:5.1f} KiB regs {reg:3d}: {n:6d} calls, {d/1e6:8.1f} ms, mean {d/n/1e3:6.1f} us, "
          f"requested {b/1e9:7.2f} GB -> {b/d:6.0f} GB/s")
# per-call distribution by grid size (items)
for nm in ("gate_up_kernel", "down_kernel"):
    by = collections.defaultdict(list)
    for s, d, gx, bx, reg, sm in rows:
        if names[s] == nm:
            by[(gx // 64) * 64].append((d, gx * (bx // 2) * (1296 if nm == "gate_up_kernel" else 648)))
    print(nm, "by grid (items, rounded to 64): calls, mean us, GB/s")
    for g in sorted(by)[:14]:
        v = by[g]; dd = sum(x for x, _ in v); bb = sum(y for _, y in v)
        print(f"   {g:6d}: {len(v):6d} {dd/len(v)/1e3:7.1f} {bb/dd:6.0f}")
