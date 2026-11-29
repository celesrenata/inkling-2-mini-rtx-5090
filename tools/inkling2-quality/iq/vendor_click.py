"""Add pallets/click to the corpus (additive: the basalt and qwen entries of corpus/MANIFEST.json are not touched).
Usage: python3 -m iq.vendor_click /path/to/click-checkout   (from tools/inkling2-quality)

Pinned: release 8.5.1, commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1, BSD-3-Clause (pyproject `license`, LICENSE.txt
"Copyright 2014 Pallets"), checked at that commit. Only the package sources `src/click/*.py` are vendored (the
code-edit tasks import the package; Click's own tests and docs are not needed). LICENSE.txt is kept verbatim in
corpus/LICENSES/click-LICENSE.txt, and every vendored file keeps its own text unchanged. The repository is marked
`default_filler: false`, so the default filler (and every existing prompt hash) is unchanged; click is used only by
fixtures that name it."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REV = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
TAG = "8.5.1"
CAP = 5 * 1024 * 1024  # 4 MiB before click (3,773,774 B used); click adds about 0.43 MiB


def main(argv=None) -> int:
    root = Path((argv or sys.argv[1:])[0])
    rev = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if rev != REV:
        raise SystemExit(f"checkout is at {rev}, expected {REV} ({TAG})")
    lic = (root / "LICENSE.txt").read_text()
    if "Redistribution and use in source and binary forms" not in lic or "Copyright 2014 Pallets" not in lic:
        raise SystemExit("LICENSE.txt is not the expected BSD-3-Clause text")
    out = HERE / "corpus"
    m = json.loads((out / "MANIFEST.json").read_text())
    m["files"] = [f for f in m["files"] if f["repo"] != "click"]
    (out / "LICENSES" / "click-LICENSE.txt").write_text(lic)
    m["repos"]["click"] = {"rev": rev, "tag": TAG, "license": "BSD-3-Clause", "copyright": "Copyright 2014 Pallets",
                           "license_file": "LICENSES/click-LICENSE.txt", "source": "https://github.com/pallets/click",
                           "default_filler": False,
                           "scope": "src/click/*.py only (package sources, unmodified)"}
    for p in sorted((root / "src" / "click").glob("*.py")):
        data = p.read_bytes()
        rel = p.relative_to(root).as_posix()
        dst = out / "click" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        m["files"].append({"repo": "click", "rev": rev, "path": rel, "license": "BSD-3-Clause",
                           "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "file": f"click/{rel}"})
    m["total_bytes"] = sum(f["bytes"] for f in m["files"])
    m["cap_bytes"] = CAP
    if m["total_bytes"] > CAP:
        raise SystemExit("corpus exceeds the cap")
    (out / "MANIFEST.json").write_text(json.dumps(m, indent=1, ensure_ascii=True) + "\n")
    n = sum(1 for f in m["files"] if f["repo"] == "click")
    print(f"click {TAG} {rev}: {n} files; corpus total {m['total_bytes']} B of cap {CAP}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
