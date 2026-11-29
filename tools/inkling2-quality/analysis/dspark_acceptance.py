import re, sys, statistics as st
rows = []
for line in open(sys.argv[1]):
    m = re.search(r"s\d+ done\s+pp=(\d+)/(\d+)c.*?tg=(\d+) ([\d.]+)t/s(?: acc=(\d+)% dl=([\d.]+))?.*end=(\w+)", line)
    if m:
        pp, c, tg, tps, acc, dl, end = m.groups()
        rows.append((int(pp), int(c), int(tg), float(tps), int(acc) if acc else None, float(dl) if dl else None, end))
print("requests", len(rows))
for lo, hi in ((0, 32768), (32768, 65536), (65536, 200000)):
    r = [x for x in rows if lo <= x[0] < hi and x[4] is not None and x[2] >= 32]
    if r:
        print(f"prompt {lo//1024}-{hi//1024}K n={len(r)} acc median {st.median(x[4] for x in r)}% "
              f"dl median {st.median(x[5] for x in r):.2f} tg tok/s median {st.median(x[3] for x in r):.1f}")
r = [x for x in rows if x[4] is not None and x[2] >= 32]
print("all: acc p25/p50/p75", [sorted(x[4] for x in r)[int(q * len(r))] for q in (.25, .5, .75)],
      "dl p50", st.median(x[5] for x in r))
