#!/usr/bin/env python3
"""Build a hybrid .basalt pack from a base pack (GSQ-RCO IQ3_S, with or without the grafted drafter) and the native pack.

  pack_hybrid.py --base G1.basalt --native N.basalt --out OUT.basalt --name NAME \
      [--dense native|base] [--native-expert-layers 20-23,5] [--head native|base]

  --dense   which pack supplies the non-expert projection tensors that differ between the packs (attn_q/k/v/output/gate).
  --head    which pack supplies output.weight.
  --native-expert-layers  layers whose whole expert blob (all 128 experts, both gate_up and down) comes from the native pack.

Every replaced dense tensor must have the same type, shape and byte count in both packs (checked), so the base `gguf`
section is patched in place. Expert layers are re-laid contiguously in layer order with a regenerated `experts.layout`.
All other sections are copied byte for byte. Provenance goes into meta["hybrid"]. CPU only; nothing is loaded by an engine.
The engine accepting a pack that mixes NVFP4/MXFP8 and IQ expert layers is NOT established by this tool.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path

DEFAULT_TOOLS = "/nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7/tools"
N_EXPERT = 128


def parse_layers(s: str) -> set[int]:
    out: set[int] = set()
    for part in filter(None, s.split(",")):
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out


def parse_layout(text: str) -> dict[int, tuple[int, int, int, int]]:
    rows = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        layer, gu, d, off, blob = (int(x) for x in line.split())
        rows[layer] = (gu, d, off, blob)
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True); ap.add_argument("--native", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--name", required=True)
    ap.add_argument("--dense", choices=["native", "base"], default="base")
    ap.add_argument("--head", choices=["native", "base"], default="base")
    ap.add_argument("--native-expert-layers", default="")
    ap.add_argument("--blob-file", action="append", default=[], metavar="LAYER=PATH:GU:D",
                    help="expert blobs of one layer from a file of 128 consecutive blobs (e.g. mxfp8_to_nvfp4.py output), with its ggml type ids")
    ap.add_argument("--tools", default=DEFAULT_TOOLS)
    a = ap.parse_args()
    sys.path.insert(0, a.tools)
    from model_file import ModelFile, ModelWriter  # noqa: E402

    if Path(a.out).exists():
        raise SystemExit(f"refusing to overwrite {a.out}")
    B, N = ModelFile(a.base), ModelFile(a.native)
    mb, mn = json.loads(B.read("meta")), json.loads(N.read("meta"))
    lb, ln = parse_layout(B.read("experts.layout").decode()), parse_layout(N.read("experts.layout").decode())
    nat_layers = parse_layers(a.native_expert_layers)
    if set(lb) != set(ln):
        raise SystemExit("layer sets differ between packs")
    bad = nat_layers - set(ln)
    if bad:
        raise SystemExit(f"no such layers: {sorted(bad)}")

    # dense patches
    gb, gn = B.section("gguf"), N.section("gguf")
    patch = []
    for name, eb in mb["tensors"].items():
        if eb.get("section", "gguf") != "gguf":
            continue
        en = mn["tensors"].get(name)
        if en is None:
            continue
        pick = (a.head if name == "output.weight" else a.dense) == "native"
        if not pick:
            continue
        if (eb["type"], eb["shape"], eb["bytes"]) != (en["type"], en["shape"], en["bytes"]):
            raise SystemExit(f"{name}: type/shape/bytes differ between packs; cannot patch in place")
        patch.append((name, eb["offset"], en["offset"], eb["bytes"]))
    with open(a.base, "rb") as fb, open(a.native, "rb") as fn:
        fb.seek(gb[0]); gguf = bytearray(fb.read(gb[1]))
        changed = []
        for name, ob, on, n in patch:
            fn.seek(gn[0] + on); new = fn.read(n)
            if bytes(gguf[ob:ob + n]) != new:
                gguf[ob:ob + n] = new; changed.append(name)

    # experts
    files = {}
    for spec in a.blob_file:
        l, _, rest = spec.partition("="); path, gu_s, d_s = rest.rsplit(":", 2)
        size = Path(path).stat().st_size
        if size % N_EXPERT:
            raise SystemExit(f"{path}: {size} is not 128 whole blobs")
        files[int(l)] = (path, int(gu_s), int(d_s), size // N_EXPERT)
    if files.keys() & nat_layers:
        raise SystemExit("a layer is both native and from a blob file")
    rows, chunks_src, off = [], [], 0
    for layer in sorted(lb):
        if layer in files:
            path, gu, d, blob = files[layer]
            src, o = "file:" + path, 0
        else:
            src, (gu, d, o, blob) = ("native", ln[layer]) if layer in nat_layers else ("base", lb[layer])
        rows.append((layer, gu, d, off, blob, src)); chunks_src.append((src, o, blob * N_EXPERT)); off += blob * N_EXPERT
    nvfp4 = any(r[1] == 40 for r in rows)
    head = ("# experts v6: layer gu_type d_type offset blob_bytes (n_expert 128, total %d)" % off
            + ("; an NVFP4 blob ends in FP32 {s_gate, s_up, s_down, 0}" if nvfp4 else ""))
    layout = (head + "\n" + "\n".join(f"{l} {gu} {d} {o} {b}" for l, gu, d, o, b, _ in rows) + "\n").encode()
    esec = {"base": (a.base, B.section("experts")[0]), "native": (a.native, N.section("experts")[0])}

    def expert_chunks():
        for src, o, size in chunks_src:
            path, base_off = (src[5:], 0) if src.startswith("file:") else esec[src]
            with open(path, "rb") as f:
                f.seek(base_off + o); left = size
                while left:
                    b = f.read(min(64 << 20, left))
                    if not b:
                        raise IOError("short read")
                    left -= len(b); yield b

    meta = dict(mb)
    meta["name"] = a.name
    meta["hybrid"] = {"base": Path(a.base).name, "native": Path(a.native).name, "dense": a.dense, "head": a.head,
                      "native_expert_layers": sorted(nat_layers), "blob_files": {str(k): v[0] for k, v in files.items()}, "dense_tensors_replaced": changed,
                      "expert_layers": [{"layer": l, "gu_type": gu, "d_type": d, "blob_bytes": b, "source": s} for l, gu, d, _, b, s in rows]}
    meta["name"] = a.name
    meta_b = json.dumps(meta, ensure_ascii=False, separators=(",", ":")).encode()

    w = ModelWriter(a.out)
    for name in B.names():
        if name == "meta":
            continue
        if name == "experts":
            w.add_chunks("experts", expert_chunks())
        elif name == "experts.layout":
            w.add_bytes(name, layout)
        elif name == "gguf":
            w.add_bytes(name, bytes(gguf))
        else:
            o, s = B.section(name); w.add_file(name, a.base, o, s)
    w.add_bytes("meta", meta_b)
    w.close()
    M = ModelFile(a.out)
    ok = all(M.verify(n) for n in M.names())
    print(f"{a.out}: {Path(a.out).stat().st_size} B, sections verified={ok}, dense tensors replaced={len(changed)}, "
          f"native expert layers={sorted(nat_layers)}, blob-file layers={sorted(files)}, experts total={off} B")
    if not ok:
        raise SystemExit("verification failed")


if __name__ == "__main__":
    main()
