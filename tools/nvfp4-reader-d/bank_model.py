#!/usr/bin/env python3
"""CPU-only shared-memory bank model for NVFP4 reader generation D (patch 0006, attn_nvfp4_d.cu).

Model: 32 banks of 4 B. A 32-bit or narrower access is served in one phase by the whole warp, a 64-bit access in 2 phases of
16 lanes, a 128-bit access in 4 phases of 8 lanes (lanes 8p..8p+7), an ldmatrix matrix (8 rows of 16 B) in one phase each.
A phase costs the largest number of DISTINCT 4 B words that fall in one bank (lanes on the same word are a broadcast, or for
stores two halves of one word). wavefronts = sum of the phase costs; "ideal" is the number of phases.

Each pattern below is the exact address function of the kernel code (see attn_nvfp4_d.cu), evaluated for every warp position
that changes the pattern. The b2 patterns (attn_mma_kernel RD=2) are listed first for comparison.

Acceptance (plan item 3): decode stores, raw-ring reads, score reads (LDS.128), prob stores and ldmatrix rows run at the ideal
wavefront count; the mma C-fragment score stores are at most 2-way. Exit status 0 only if all of that holds.
"""
import sys

BANKS = 32


def phase_cost(words):
    """words: iterable of 4-byte word indexes touched in one phase -> max distinct words in one bank."""
    per_bank = {}
    for w in set(words):
        per_bank.setdefault(w % BANKS, set()).add(w)
    return max((len(v) for v in per_bank.values()), default=0)


def wavefronts(lane_addrs, width):
    """lane_addrs: 32 byte addresses (None = inactive lane); width in bytes (2, 4, 8, 16). Returns (wavefronts, ideal)."""
    lanes_per_phase = {2: 32, 4: 32, 8: 16, 16: 8}[width]
    total, ideal = 0, 0
    for p in range(0, 32, lanes_per_phase):
        words = []
        for a in lane_addrs[p:p + lanes_per_phase]:
            if a is None:
                continue
            words.extend(range(a // 4, (a + max(width, 4) - 1) // 4 + 1) if width >= 4 else [a // 4])
        if words:
            total += phase_cost(words)
            ideal += 1
    return total, ideal


def ldmatrix(row_addrs_per_matrix):
    """Each matrix: 8 row addresses of 16 B."""
    total = 0
    for rows in row_addrs_per_matrix:
        total += phase_cost([w for a in rows for w in range(a // 4, a // 4 + 4)])
    return total, len(row_addrs_per_matrix)


# ---- constants of the kernel -----------------------------------------------------------------------------------------------
LD_H = 136            # kvs row pitch in halves (272 B)
RING_PITCH = 80       # raw ring row pitch in bytes
SCORE_PITCH_F = 64    # score row pitch in floats; P (halves) aliases the first 128 B of the row


def score_unit(row, u):
    """Physical 16 B unit (0..15) of logical unit u of a row's scores (and of P's units 0..7 with u < 8, no member term)."""
    return u ^ (row & 7) ^ (((u >> 3) & 1) << 1)


def score_float(row, key):
    """float index in the tile of the score of logical key 0..63 of `row` (quad layout: key = 4i + m + 32h -> 16m + i + 8h)."""
    h, kk = key >> 5, key & 31
    i, m = kk >> 2, kk & 3
    j = 16 * m + i + 8 * h
    u = j >> 2
    return row * SCORE_PITCH_F + 4 * score_unit(row, u) + (j & 3)


def p_half(row, key):
    """half index in the tile of the probability of logical key of `row` (unit XOR row & 7)."""
    u = key >> 3
    return row * SCORE_PITCH_F * 2 + 8 * (u ^ (row & 7)) + (key & 7)


def b2_score_float(row, key):
    return row * 65 + key


def b2_p_half(row, key):
    return row * 130 + key  # sp row is 65 floats = 130 halves


results = []   # (name, wavefronts, ideal, limit_ratio)


def report(name, wf, ideal, limit=1.0, note=""):
    ok = wf <= ideal * limit
    results.append((name, wf, ideal, ok))
    print(f"{name:<58} wavefronts={wf:>2} ideal={ideal:>2} {'ok' if ok else 'FAIL'} {note}")


def worst(fn, positions):
    """fn(position) -> (wavefronts, ideal); returns the worst ratio case."""
    best = None
    for pos in positions:
        wf, ideal = fn(pos)
        if best is None or wf / ideal > best[0] / best[1]:
            best = (wf, ideal)
    return best


def main():
    print("== b2 (attn_mma_kernel RD=2), for comparison ==")
    # commit_stage: idx = tid + 128 j, cell = idx / 4, q = idx & 3, store kvs[cell][q*32 + 8 i] (16 B)
    def b2_decode_store(pos):
        warp, i = pos
        lanes = []
        for lane in range(32):
            idx = warp * 32 + lane
            cell, q = idx // 4, idx & 3
            lanes.append(cell * LD_H * 2 + (q * 32 + 8 * i) * 2)
        return wavefronts(lanes, 16)
    wf, ideal = worst(b2_decode_store, [(w, i) for w in range(4) for i in range(4)])
    report("b2 decode STS.128 kvs[cell][32q+8i]", wf, ideal, 99, "(the 2-way of the profile)")

    def b2_score_store(pos):
        t, nc, e = pos
        lanes = []
        for lane in range(32):
            g, c = lane >> 2, lane & 3
            lanes.append((b2_score_float(t * 16 + g, nc * 8 + 2 * c + e)) * 4)
        return wavefronts(lanes, 4)
    wf, ideal = worst(b2_score_store, [(t, nc, e) for t in range(2) for nc in range(8) for e in range(2)])
    report("b2 score STS.32 sp[g].s[nc*8+2c+e] (pitch 65)", wf, ideal, 99)

    print("== d1 (attn_nvfp4_d_kernel VER 1) ==")

    # decode: lane = q*8 + c8, cell = 8*(warp + 4 j) + c8; K or V, 4 stores kvs[cell][32 q + 8 i]
    def decode_store(pos):
        warp, j, i = pos
        lanes = []
        for lane in range(32):
            q, c8 = lane >> 3, lane & 7
            cell = 8 * (warp + 4 * j) + c8
            lanes.append(cell * LD_H * 2 + (32 * q + 8 * i) * 2)
        return wavefronts(lanes, 16)
    wf, ideal = worst(decode_store, [(w, j, i) for w in range(4) for j in range(2) for i in range(4)])
    report("decode STS.128 kvs[cell][32q+8i]", wf, ideal)

    def ring_read(pos):
        warp, j = pos
        lanes = []
        for lane in range(32):
            q, c8 = lane >> 3, lane & 7
            cell = 8 * (warp + 4 * j) + c8
            lanes.append(cell * RING_PITCH + 16 * q)
        return wavefronts(lanes, 16)
    wf, ideal = worst(ring_read, [(w, j) for w in range(4) for j in range(2)])
    report("ring LDS.128 slot[cell*80+16q]", wf, ideal)

    def scale_read(pos):
        warp, j = pos
        lanes = []
        for lane in range(32):
            q, c8 = lane >> 3, lane & 7
            cell = 8 * (warp + 4 * j) + c8
            lanes.append(cell * RING_PITCH + 64 + 2 * q)
        return wavefronts(lanes, 2)
    wf, ideal = worst(scale_read, [(w, j) for w in range(4) for j in range(2)])
    report("ring LDS.U16 scale slot[cell*80+64+2q]", wf, ideal)

    def kfrag(pos):
        nc, k = pos
        mats = []
        for mi in range(2):   # ldmatrix.x2: matrix 0 = k..k+7 halves, matrix 1 = k+8..k+15
            mats.append([(nc * 8 + r) * LD_H * 2 + (k + 8 * mi) * 2 for r in range(8)])
        return ldmatrix(mats)
    wf, ideal = worst(kfrag, [(nc, k) for nc in range(8) for k in range(0, 128, 16)])
    report("ldmatrix.x2 K B-fragment kvs[nc*8+r][k+8mi]", wf, ideal)

    def vfrag(pos):
        kk, warp, n = pos
        mats = []
        for mi in range(2):   # ldmatrix.x2.trans: matrix mi = keys kk+8mi .. +7, dims warp*32+n*8
            mats.append([(kk + 8 * mi + r) * LD_H * 2 + (warp * 32 + n * 8) * 2 for r in range(8)])
        return ldmatrix(mats)
    wf, ideal = worst(vfrag, [(kk, w, n) for kk in range(0, 64, 16) for w in range(4) for n in range(4)])
    report("ldmatrix.x2.trans V B-fragment kvs[kk+r][32w+8n]", wf, ideal)

    def score_cstore(pos):
        t, nc, e = pos
        lanes = []
        for lane in range(32):
            g, c = lane >> 2, lane & 3
            lanes.append(score_float(t * 16 + g, nc * 8 + 2 * c + e) * 4)
        return wavefronts(lanes, 4)
    wf, ideal = worst(score_cstore, [(t, nc, e) for t in range(2) for nc in range(8) for e in range(2)])
    report("score STS.32 (mma C fragment, row g)", wf, ideal, 2.0, "(<= 2-way)")

    def score_cstore8(pos):
        t, nc, e = pos
        lanes = []
        for lane in range(32):
            g, c = lane >> 2, lane & 3
            lanes.append(score_float(t * 16 + g + 8, nc * 8 + 2 * c + e) * 4)
        return wavefronts(lanes, 4)
    wf, ideal = worst(score_cstore8, [(t, nc, e) for t in range(2) for nc in range(8) for e in range(2)])
    report("score STS.32 (mma C fragment, row g+8)", wf, ideal, 2.0, "(<= 2-way)")

    def score_read(pos):
        warp, kp = pos
        lanes = []
        for lane in range(32):
            row, m = warp * 8 + (lane >> 2), lane & 3
            u = 4 * m + kp   # logical unit
            lanes.append((row * SCORE_PITCH_F + 4 * score_unit(row, u)) * 4)
        return wavefronts(lanes, 16)
    wf, ideal = worst(score_read, [(w, kp) for w in range(4) for kp in range(4)])
    report("score LDS.128 (quad member m, unit 4m+k')", wf, ideal)

    def p_store(pos):
        warp, i, h = pos
        lanes = []
        for lane in range(32):
            row, m = warp * 8 + (lane >> 2), lane & 3
            key = 4 * i + m + 32 * h
            lanes.append(p_half(row, key) * 2)
        return wavefronts(lanes, 2)
    wf, ideal = worst(p_store, [(w, i, h) for w in range(4) for i in range(8) for h in range(2)])
    report("P STS.U16 (quad member, key 4i+m+32h)", wf, ideal)

    def p_ldmatrix(pos):
        t, kk = pos
        mats = []
        for mi in range(4):   # ldmatrix.x4: (rows 0-7, k), (rows 8-15, k), (rows 0-7, k+8), (rows 8-15, k+8)
            r0 = 8 * (mi & 1)
            col = kk + 8 * (mi >> 1)
            mats.append([p_half(t * 16 + r0 + r, col) * 2 for r in range(8)])
        return ldmatrix(mats)
    wf, ideal = worst(p_ldmatrix, [(t, kk) for t in range(2) for kk in range(0, 64, 16)])
    report("ldmatrix.x4 P A-fragment", wf, ideal)

    bad = [r for r in results if not r[3]]
    print("bank_model:", "all patterns within the acceptance limits" if not bad else f"{len(bad)} pattern(s) over the limit")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
