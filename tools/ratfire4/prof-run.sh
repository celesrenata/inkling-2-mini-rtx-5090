#!/usr/bin/env bash
# One P1.1 capture: start a load on the private port, wait WAIT s (prompt reading), capture SECS s of nsys, wait for the load.
#   prof-run.sh <name> <cell> <mix> <max-tokens> <fill> <wait-s> <secs>
set -u
NAME=$1; CELL=$2; MIX=$3; MAXTOK=$4; FILL=$5; WAIT=$6; SECS=$7
HERE=$(cd "$(dirname "$0")" && pwd); OUT="$HERE/../../results/ratfire4/prof"; mkdir -p "$OUT"
timeout 1200 "$HERE/../inkling2-load/inkling2-load" run --run-id "$NAME" --endpoint http://127.0.0.1:18177 --model inkling-2-mini \
  --cells "$CELL" --mix "$MIX" --turns 1 --max-tokens "$MAXTOK" --fill "$FILL" --chars-per-token 2.997 --temperature 0 \
  --out "$OUT/load-$NAME" > "$OUT/load-$NAME.log" 2>&1 &
LP=$!
sleep "$WAIT"
ssh root@esnixi "D=/var/lib/inkling2-rtx/rf3; wc -l < \$D/prof1.draft.batch > /tmp/b0 2>/dev/null; wc -l < \$D/prof1.draft > /tmp/w0 2>/dev/null; bash /root/prof-serve.sh cap $NAME $SECS 2>/dev/null | tail -1;
  tail -n +\$((\$(cat /tmp/b0)+1)) \$D/prof1.draft.batch > /var/lib/inkling2-rtx/prof/$NAME.draft.batch; tail -n +\$((\$(cat /tmp/w0)+1)) \$D/prof1.draft > /var/lib/inkling2-rtx/prof/$NAME.draft"
wait $LP
tail -1 "$OUT/load-$NAME.log"
