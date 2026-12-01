"""Viper accumulation micro-test, step 1: real operands for one 16x8x128 QK tile (two m16n8k64 steps).
A = 16 query rows (rotated q of the dump, one E2M1 term, legacy block scales), B = 8 stored keys (f6, r128). Writes
operands.bin (A codes 16x64 B, A scales 16x8 B, B codes 8x64 B, B scales 8x8 B) and ref.f64 (the exact dot of the dequantised
operands, 16x8, k = 0..63, 64..127 and total).  uv run --with numpy python mma_acc_gen.py DUMP VISIT OUTDIR"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "nvfp4-accuracy"))
import nvfp4_eval as ev
F32 = np.float32
def pack(codes):
    c = codes.reshape(codes.shape[0], -1).astype(np.uint8)
    return (c[:, 0::2] | (c[:, 1::2] << 4)).astype(np.uint8)
def main():
    dump, visit, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    os.makedirs(out, exist_ok=True)
    m, vis = ev.read_dump(dump)
    v = vis[visit]
    rng = np.random.default_rng(7)
    ntile = 64
    blobs, refs, qf32, rtrue = [], [], [], []
    for t in range(ntile):
        qi, head = rng.integers(0, len(m["qpos"])), 3 * int(rng.integers(0, 8))
        q = ev.rotate(v["q"][qi, head:head + 3].astype(F32), "r128")
        qrows = np.concatenate([q] * 6)[:16]
        qrows = qrows + F32(0.0) * rng.standard_normal(qrows.shape).astype(F32)
        kv = int(rng.integers(0, 8))
        p0 = int(rng.integers(0, m["n_pos"] - 8))
        k = ev.rotate(v["k"][p0:p0 + 8, kv].astype(F32), "r128")
        qdq, qc, qs = ev.legacy_blocks(qrows.reshape(-1, 16))
        kdq, kc, ks = ev.quantize_blocks("f6", k.reshape(-1, 16))
        qdq, kdq = qdq.reshape(16, 128), kdq.reshape(8, 128)
        qf32.append(qrows.astype(F32).ravel())
        ref_true = qrows.astype(np.float64) @ kdq.astype(np.float64).T
        ref = qdq.astype(np.float64) @ kdq.astype(np.float64).T
        ref0 = qdq[:, :64].astype(np.float64) @ kdq[:, :64].astype(np.float64).T
        blobs.append(np.concatenate([pack(qc.reshape(16, 128)).ravel(), qs.reshape(16, 8).astype(np.uint8).ravel(),
                                     pack(kc.reshape(8, 128)).ravel(), ks.reshape(8, 8).astype(np.uint8).ravel()]))
        rtrue.append(ref_true.ravel())
        refs.append(np.concatenate([ref0.ravel(), (ref - ref0).ravel(), ref.ravel()]))
    np.concatenate(blobs).astype(np.uint8).tofile(os.path.join(out, "operands.bin"))
    np.concatenate(refs).astype(np.float64).tofile(os.path.join(out, "ref.f64"))
    np.concatenate(qf32).astype(np.float32).tofile(os.path.join(out, "q.f32"))
    np.concatenate(rtrue).astype(np.float64).tofile(os.path.join(out, "ref_true.f64"))
    print("tiles", ntile, "bytes per tile", len(blobs[0]))
main()
