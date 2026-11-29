#!/usr/bin/env python3
"""Parking exactness check (prefix-reuse workstream). Hypothesis: a conversation parked to host RAM
(--conversation-cache-mib) and restored gives the same greedy tokens as a cold read of the same prompt.

  park_exact.py ENGINE PACK FIXTURE_IDS KV [extra engine words...]

One-slot engine with parking on: A (4,007 ids) -> B (unrelated 4,000 ids, evicts A from the slot, A is parked)
-> A + suffix (600 ids; must restore A). Reference: a fresh engine, parking off, cache off, reads A + suffix cold.
Prints the engine's reuse lines, whether A was parked and restored, and the first differing generated token."""
import subprocess
import sys

ENGINE, PACK, IDS, KV = sys.argv[1:5]
EXTRA = sys.argv[5:]
ids = [x for x in open(IDS).read().replace("\n", ",").split(",") if x.strip()]
A, B, SUF = ids[0:4007], ids[8000:12000], ids[5000:5600]
N = 256


class Engine:
    def __init__(self, words, log):
        self.log = open(log, "w")
        self.p = subprocess.Popen([ENGINE, "--model", PACK, "--gpu", "0", "--serve", "--batch", "1", "--kv", KV,
                                   "--max-context", "16384"] + words, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=self.log, text=True, bufsize=1)
        while not self.p.stdout.readline().startswith("READY"):
            pass

    def gen(self, toks):
        self.p.stdin.write(f"BGEN 0 {N} {','.join(toks)}\n")
        self.p.stdin.flush()
        out = []
        while True:
            f = self.p.stdout.readline().split()
            if not f:
                continue
            if f[0] == "T":
                out.append(int(f[1]))
            elif f[0] == "BT":
                out.extend(int(x) for x in f[2:])
            elif f[0] == "BDONE" or (f[0] == "BADM" and f[2] == "0"):
                return out
            elif f[0] == "ERR":
                raise SystemExit(" ".join(f))

    def stop(self):
        self.p.stdin.write("QUIT\n")
        self.p.stdin.flush()
        self.p.wait(timeout=120)
        self.log.close()


warm = Engine(["--prompt-cache", "6", "--conversation-cache-mib", "8192", "--conversation-cache-slots", "8",
               "--conversation-cache-min-free-mib", "1024"] + EXTRA, "/tmp/park-warm.log")
warm.gen(A)
warm.gen(B)
got = warm.gen(A + SUF)
warm.stop()
cold = Engine(["--prompt-cache", "0"] + EXTRA, "/tmp/park-cold.log")
ref = cold.gen(A + SUF)
cold.stop()
log = open("/tmp/park-warm.log").read()
for line in log.splitlines():
    if "reused" in line or "park" in line.lower() or "left VRAM" in line or "restor" in line.lower():
        print("warm:", line[:170])
diff = next((i for i, (x, y) in enumerate(zip(got, ref)) if x != y), None)
print(f"kv={KV} tokens warm {len(got)} cold {len(ref)} first differing token: {diff}")
print("PARK_EXACT", "IDENTICAL" if diff is None and len(got) == len(ref) else "DIFFERS")
