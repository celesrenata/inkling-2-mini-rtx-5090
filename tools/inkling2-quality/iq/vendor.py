"""Vendor the MIT-licensed corpus (python files only, 4 MiB cap) and write corpus/MANIFEST.json.
Usage: python3 -m iq.vendor   (from tools/inkling2-quality). Sources are fixed local checkouts."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

CAP = 4 * 1024 * 1024
HERE = Path(__file__).resolve().parent.parent
# name -> (checkout, subdirs to take .py files from, license, copyright)
SOURCES = {
    "basalt": ("/tmp/inkling-up/basalt", ("serve", "tools"), "MIT", "Copyright (c) 2026 Jesús Gulfo"),
    "qwen": ("/tmp/inkling-up/qwen", ("scripts",), "MIT", "Copyright (c) 2026 Masahiro Kiyota"),
}


def main() -> int:
    out = HERE / "corpus"
    files, repos, total = [], {}, 0
    for name, (root, subdirs, lic, copy) in SOURCES.items():
        rev = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
        (out / "LICENSES").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(root) / "LICENSE", out / "LICENSES" / f"{name}-LICENSE")
        repos[name] = {"rev": rev, "license": lic, "copyright": copy, "license_file": f"LICENSES/{name}-LICENSE"}
        for sub in subdirs:
            for p in sorted((Path(root) / sub).rglob("*.py")):
                if "__pycache__" in p.parts:
                    continue
                data = p.read_bytes()
                rel = p.relative_to(root).as_posix()
                dst = out / name / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
                total += len(data)
                files.append({"repo": name, "rev": rev, "path": rel, "license": lic,
                              "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                              "file": f"{name}/{rel}"})
    if total > CAP:
        print(f"corpus is {total} bytes, over the {CAP} cap", file=sys.stderr)
        return 1
    files.sort(key=lambda f: (f["repo"], f["path"]))
    (out / "MANIFEST.json").write_text(json.dumps({"total_bytes": total, "cap_bytes": CAP, "repos": repos,
                                                  "files": files}, indent=1) + "\n")
    print(f"vendored {len(files)} files, {total} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
