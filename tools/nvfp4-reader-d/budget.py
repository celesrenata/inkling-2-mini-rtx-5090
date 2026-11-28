#!/usr/bin/env python3
"""Residency budget of NVFP4 reader d3 (attn_nvfp4_d_kernel VER 3): shared bytes per block and blocks per SM.

CPU only. Layout constants mirror D3Layout in src/models/inkling2/kernels/attn_nvfp4_d.cu (patch 0008):
  raw K slot | raw V slot | score/prob tile (BM rows x 256 B) | 4 warp V panels | row state (rm, rl, ra, rpos, rlo)
Q staging (BM x 272 B) aliases the start of the blob. Exit 0 when the planned BM32 layout passes."""
import sys

SM_SMEM = 102400        # shared memory per SM that blocks can use (sm_120: 100 KB)
BLOCK_RESERVED = 1024   # reserved per block
SM_REGS = 65536
WARPS_PER_SM = 48       # 1536 threads
THREADS = 128
ROW = 80                # cache row: 64 B codes + 8 B scales + 8 B padding
CHUNK = 64
SLOT = CHUNK * ROW                  # 5120
TILE_ROW = 64 * 4                   # 64 floats per row, probabilities (fp16) alias the first half
PANEL = 16 * 40 * 2                 # 16 keys x 40 halves, one per warp
MEASURED_REGS = {32: 168, 24: 168, 16: 127}   # cuobjdump REG of attn_nvfp4_d_kernel<BM, 3>
LIMIT = 24576                       # 102400 / 4 - 1024


def layout(bm):
    tile = bm * TILE_ROW
    state = bm * 5 * 4
    q_stage = bm * (128 + 8) * 2
    total = 2 * SLOT + tile + 4 * PANEL + state
    return {"K slot": SLOT, "V slot": SLOT, "tile": tile, "panels": 4 * PANEL, "state": state, "total": total, "q_stage": q_stage}


def blocks_per_sm(smem_bytes, regs):
    by_smem = SM_SMEM // (smem_bytes + BLOCK_RESERVED)
    regs_per_warp = -(-regs * 32 // 256) * 256       # allocation unit: 256 registers per warp
    by_regs = SM_REGS // (regs_per_warp * (THREADS // 32))
    by_warps = WARPS_PER_SM // (THREADS // 32)
    return min(by_smem, by_regs, by_warps), by_smem, by_regs


def main():
    regs = int(sys.argv[1]) if len(sys.argv) > 1 else 128
    ok_all = True
    for bm in (32, 24, 16):
        lay = layout(bm)
        assert lay["q_stage"] <= lay["total"] - lay["state"], "Q staging must stay clear of the row state"
        n, by_smem, by_regs = blocks_per_sm(lay["total"], regs)
        ok = lay["total"] <= LIMIT and n >= 4
        ok_all &= ok
        parts = " + ".join(f"{k} {v}" for k, v in lay.items() if k not in ("total", "q_stage"))
        print(f"d3 BM{bm} {lay['total']} B, {n} blocks/SM: {'PASS' if ok else 'FAIL'}   ({parts}; Q stage {lay['q_stage']} B aliased; "
              f"by smem {by_smem}, by regs@{regs} {by_regs})")
    # informational: registers ptxas gave the built classes (results/*-nvfp4-reader-d-static/d3.txt); not part of the exit code
    for bm, r in MEASURED_REGS.items():
        n, by_smem, by_regs = blocks_per_sm(layout(bm)["total"], r)
        print(f"measured d3 BM{bm}: {r} regs, {layout(bm)['total']} B -> {n} blocks/SM (by smem {by_smem}, by regs {by_regs})")
    print(f"limit {LIMIT} B = {SM_SMEM} / 4 - {BLOCK_RESERVED}; 4 x 170 SMs = 680 slots >= 512 blocks")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
