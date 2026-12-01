#!/usr/bin/env bash
# Short paired A/B of two engines on the 5090 host with inkling2-rtx stopped (RATFIRE Stampede). Order is given, so a drift
# in the host (clocks, temperature, other clients) is spread over both: ab.sh <outdir> <cell> <mix> <turns> <max-tokens> <fill> A B B A
#   A = the system-483 reference engine, B = the candidate engine (set CAND to its /nix/store path of bin/basalt)
# Each leg: stop the hand-run server, start it with tools/ratfire3/serve.sh, one tiny request, then the load.
set -u
OUT=$1; CELL=$2; MIX=$3; TURNS=$4; MAXTOK=$5; FILL=$6; shift 6
HOST=${HOST:-root@192.168.133.3}; URL=${URL:-http://192.168.133.3:18081}
REF=${REF:-/nix/store/y38klx14ph0x6ghknkwy3n8v847jcw74-basalt-inkling2-ratfire-dkv4-0.5.7/bin/basalt}
CAND=${CAND:?set CAND to the candidate engine path}
HERE=$(cd "$(dirname "$0")" && pwd); LOAD="$HERE/../inkling2-load/inkling2-load"
mkdir -p "$OUT"; n=0
for leg in "$@"; do
  n=$((n+1)); tag="$n$leg"; bin=$REF; [ "$leg" = B ] && bin=$CAND
  ssh "$HOST" "bash /root/rf3-serve.sh stop >/dev/null; bash /root/rf3-serve.sh start ab$tag $bin BASALT_DSPARK_KV=nvfp4 | tail -1; curl -s -m 600 http://127.0.0.1:18081/v1/chat/completions -H 'content-type: application/json' -d '{\"model\":\"inkling-2-mini\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"max_tokens\":4}' >/dev/null"
  timeout 1500 "$LOAD" run --run-id "$tag" --endpoint "$URL" --model inkling-2-mini --cells "$CELL" --mix "$MIX" --turns "$TURNS" \
    --max-tokens "$MAXTOK" --fill "$FILL" --chars-per-token 2.997 --temperature 0 --out "$OUT/$tag" 2>&1 | tail -1 | sed "s/^/$tag /" | tee -a "$OUT/summary.txt"
done
