#!/usr/bin/env python3
"""Tensor manifest of a .basalt pack and a tensor-by-tensor comparison of two packs (CPU only, read only).

  pack_manifest.py manifest PACK -o OUT.json [--tools DIR]
  pack_manifest.py compare  A.json B.json -o OUT.md

`--tools` is the `tools` directory of a Basalt build (default: the production build) and supplies model_file.py.
The manifest lists, per tensor: name, section, type, shape, bytes, sha256 of the stored bytes. Sections are mapped,
not read into memory.
"""
from __future__ import annotations
import argparse, hashlib, json, mmap, sys
from pathlib import Path

DEFAULT_TOOLS = "/nix/store/nzc8isnirj53n1w087nrd3wzmlcii44v-basalt-inkling2-ratfire-spec-0.5.7/tools"


def manifest(pack: str, tools: str) -> dict:
    sys.path.insert(0, tools)
    sys.path.insert(0, str(Path(tools) / "convert"))
    from model_file import ModelFile  # noqa: E402
    m = ModelFile(pack)
    meta = json.loads(m.read("meta"))
    out = {"pack": pack, "size": Path(pack).stat().st_size, "sections": m.names(),
           "meta_sha256": hashlib.sha256(m.read("meta")).hexdigest(),
           "dspark_kv": {k: v for k, v in meta.get("gguf_kv", {}).items() if ".dspark." in k},
           "n_vocab": len(meta.get("gguf_kv", {}).get("tokenizer.ggml.tokens", [])),
           "tokens_sha256": hashlib.sha256(json.dumps(meta.get("gguf_kv", {}).get("tokenizer.ggml.tokens", [])).encode()).hexdigest(),
           "tensors": {}}
    with open(pack, "rb") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        base = {}
        for name in m.names():
            off, size = m.section(name)
            base[name] = off
        for name, e in meta["tensors"].items():
            sec = e.get("section", "gguf")
            a = base[sec] + e["offset"]
            out["tensors"][name] = {"section": sec, "type": e["type"], "shape": e["shape"], "bytes": e["bytes"],
                                    "sha256": hashlib.sha256(mm[a:a + e["bytes"]]).hexdigest()}
    return out


def compare(a: dict, b: dict) -> str:
    ta, tb = a["tensors"], b["tensors"]
    only_a = sorted(set(ta) - set(tb)); only_b = sorted(set(tb) - set(ta))
    same, diff_type, diff_data = [], [], []
    for n in sorted(set(ta) & set(tb)):
        x, y = ta[n], tb[n]
        if x["type"] != y["type"] or x["shape"] != y["shape"]:
            diff_type.append(n)
        elif x["sha256"] != y["sha256"]:
            diff_data.append(n)
        else:
            same.append(n)
    ex = lambda n: ".exps." in n or "ffn_" in n and "exp" in n
    lines = [f"# Pack comparison\n\nA: `{a['pack']}`\nB: `{b['pack']}`\n",
             f"- token list identical: {a['tokens_sha256'] == b['tokens_sha256']} (n_vocab {a['n_vocab']} / {b['n_vocab']})",
             f"- identical tensors: {len(same)}; type/shape differ: {len(diff_type)}; same type, different bytes: {len(diff_data)}; only in A: {len(only_a)}; only in B: {len(only_b)}\n"]
    for title, names, ref in (("Type or shape differs", diff_type, True), ("Same type, different bytes", diff_data, False)):
        lines.append(f"## {title}\n\n| tensor | A type | B type | A shape | B shape | A bytes | B bytes |\n|---|---|---|---|---|---:|---:|")
        for n in names:
            x, y = ta[n], tb[n]
            lines.append(f"| {n} | {x['type']} | {y['type']} | {x['shape']} | {y['shape']} | {x['bytes']} | {y['bytes']} |")
        lines.append("")
    lines.append("## Only in A\n\n" + "\n".join(f"- {n} ({ta[n]['type']} {ta[n]['shape']})" for n in only_a) + "\n")
    lines.append("## Only in B\n\n" + "\n".join(f"- {n} ({tb[n]['type']} {tb[n]['shape']})" for n in only_b) + "\n")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("manifest"); p.add_argument("pack"); p.add_argument("-o", required=True); p.add_argument("--tools", default=DEFAULT_TOOLS)
    c = sub.add_parser("compare"); c.add_argument("a"); c.add_argument("b"); c.add_argument("-o", required=True)
    a = ap.parse_args()
    if a.cmd == "manifest":
        Path(a.o).write_text(json.dumps(manifest(a.pack, a.tools), indent=1))
    else:
        Path(a.o).write_text(compare(json.load(open(a.a)), json.load(open(a.b))))


if __name__ == "__main__":
    main()
