#!/usr/bin/env python3
"""Drafter (DSpark) share of decode kernel time from an nsys sqlite export (RATFIRE Scurry).
Usage: drafter-share.py c1.sqlite [c4.sqlite ...]

Classes by kernel name: drafter-only kernels (DSpark block, head, recurrence, its window attention at head width 128 and its
window gemm), kernels both models may launch (reported apart), the rest target. Summed kernel time, not wall time."""
import re
import sqlite3
import sys

DRAFTER = [
    ("ds window gemm (NVFP4 block products)", r"wgemm::detail::wgemm_kernel|wgemm::.*norm_pack_kernel|wgemm::.*pack_kernel"),
    ("ds window attention (gqa decode_mma<128>)", r"decode_mma_kernel<\(int\)128|decode_merge_kernel<\(int\)128"),
    ("ds head screen / pick", r"head_base|head_step|head_final|head_exact|screen_cols|screen_rows|pack_draft_rows"),
    ("ds recurrence (markov)", r"markov_step"),
    ("ds context commit / block prep", r"kv_commit_batch|block_qk_prep|block_inputs|mix_batch_kernel|inkling2::<unnamed>::mix_kernel"),
]
SHARED = [
    ("shared q8 planes gemv (ds k_ctx/v_ctx and others)", r"native_q8p_chain_gemv"),
    ("shared bf16 gemv", r"bf16_gemv|mmvf"),
    ("shared quantize q8_1", r"quantize_q8_1"),
    ("shared rms_norm_rows", r"rms_norm_rows_kernel"),
]


def analyse(path):
    db = sqlite3.connect(path)
    names = dict(db.execute("select id, value from StringIds"))
    rows = db.execute("select start, end, demangledName from CUPTI_ACTIVITY_KIND_KERNEL").fetchall()
    total = 0
    by = {}
    span0, span1 = min(r[0] for r in rows), max(r[1] for r in rows)
    for s, e, n in rows:
        name = names.get(n, str(n))
        d = e - s
        total += d
        cls = "target (everything else)"
        for label, pat in DRAFTER + SHARED:
            if re.search(pat, name):
                cls = label
                break
        by[cls] = by.get(cls, 0) + d
    print(f"== {path}: span {(span1 - span0) / 1e9:.2f} s, summed kernel time {total / 1e9:.2f} s, {len(rows)} kernels")
    ds = 0
    for label, _ in DRAFTER:
        t = by.get(label, 0)
        ds += t
        print(f"  {label:50s} {t / 1e6:9.1f} ms  {100 * t / total:5.2f}%")
    print(f"  {'DRAFTER-ONLY TOTAL':50s} {ds / 1e6:9.1f} ms  {100 * ds / total:5.2f}%")
    for label, _ in SHARED:
        t = by.get(label, 0)
        print(f"  {label:50s} {t / 1e6:9.1f} ms  {100 * t / total:5.2f}%")
    t = by.get("target (everything else)", 0)
    print(f"  {'target (everything else)':50s} {t / 1e6:9.1f} ms  {100 * t / total:5.2f}%")


for p in sys.argv[1:]:
    analyse(p)
