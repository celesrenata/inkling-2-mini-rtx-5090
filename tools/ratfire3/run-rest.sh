#!/usr/bin/env bash
# The remaining RATFIRE Scurry runs with inkling2-rtx stopped and servers run by hand (serve.sh), no windows.
# Mac side. Usage: run-rest.sh <results-dir>
set -u
HERE=$(cd "$(dirname "$0")" && pwd); OUT=${1:?}; mkdir -p "$OUT"; HOST=root@192.168.133.3
B=/nix/store/y38klx14ph0x6ghknkwy3n8v847jcw74-basalt-inkling2-ratfire-dkv4-0.5.7/bin/basalt
T=/nix/store/lipy3g1nwhcrscngxxm30vpb253vzmkw-basalt-inkling2-ratfire-dkv4-tests-0.5.7/bin
R() { ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$HOST" "$@"; }
LOG='L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1)'
fetch() { scp -q "$HOST:/var/lib/inkling2-rtx/rf3/$1.draft*" "$OUT/" 2>/dev/null; R "$LOG; grep -a 'basalt serve: prompt\|KV pool' \$L | tail -400" > "$OUT/$1.engine-lines.txt"; }
up() { R "bash /root/rf3-serve.sh start $1 $B ${*:2}" | tee -a "$OUT/serve.log"; }
down() { R "bash /root/rf3-serve.sh stop" | tee -a "$OUT/serve.log"; }
# 1. short fixtures, c3 already up when this starts (STARTED=c3), then c4
[ "${STARTED:-}" = c3 ] || up c3 BASALT_DSPARK_KV=int8 BASALT_DSPARK_W=f6
"$HERE/perf-bench.sh" c3 "$OUT" > "$OUT/c3.log" 2>&1; fetch c3; down
up c4 BASALT_DSPARK_KV=nvfp4 BASALT_DSPARK_W=f6
"$HERE/perf-bench.sh" c4 "$OUT" > "$OUT/c4.log" 2>&1; fetch c4; down
# 2. the NVFP4 parity tests and the window-attention bench (no server)
R "for t in 'inkling2_dspark_parity' 'gqa_window_parity' 'gqa_window_parity --bench'; do echo \"== \$t\"; timeout 600 flock -x /run/arcane-gpu/5090.lock $T/\$t; echo \"rc=\$?\"; done" > "$OUT/parity.txt" 2>&1
# 3. long context + checkpoints: int8 drafter KV, then NVFP4 (KVL picks the candidate's drafter weights)
for c in c1:BASALT_DSPARK_KV=int8 c2:BASALT_DSPARK_KV=nvfp4; do
  id=${c%%:*}; env=${c#*:}
  up $id-l $env; "$HERE/long-bench.sh" $id-l "$OUT" > "$OUT/$id-l.log" 2>&1; fetch $id-l; down
  tagb=$id-lb; [ $id = c2 ] && tagb=$id-lbc
  up $tagb $env; "$HERE/long-bench.sh" $tagb "$OUT" > "$OUT/$tagb.log" 2>&1; fetch $tagb; down
done
R "systemctl start inkling2-rtx"; echo "service started again: rc=$?"
echo done > "$OUT/done"
