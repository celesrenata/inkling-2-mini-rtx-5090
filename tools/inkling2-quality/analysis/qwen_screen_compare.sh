Q=/home/celes/inkling-evidence/qwen/2026-11-29-screen-full3-s1234/run
F=/home/celes/inkling-evidence/quality/full3
PY=/nix/store/df7svziz5wd7ivzg1rn0zb3rka09w4j9-python3-3.14.10-env/bin/python
C=/home/celes/full3-cmp
for c in nvfp4-f6 fp8; do
  mkdir -p $C/nokld-$c
  $PY - $F/$c/results.json $C/nokld-$c/results.json <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
r["kld"] = {}
r["items"] = [i for i in r["items"] if i["test"] != "kld"]
json.dump(r, open(sys.argv[2], "w"))
PY
  echo "=== Qwen (a) vs Inkling $c (b)"
  $PY /home/celes/iq-cur/inkling2-quality compare-models $Q $C/nokld-$c --allow-missing-key --out $C/qwen-vs-$c 2>&1 | grep -vE "^  ctx" | head -32
done
