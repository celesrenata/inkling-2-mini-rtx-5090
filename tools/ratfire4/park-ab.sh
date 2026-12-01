#!/usr/bin/env bash
# P0.1 park/restore A/B under KV-pool pressure on the private port (RATFIRE Stampede). For each engine leg: restart the
# hand-run server with the pool capped (--vram-reserve-mib), run a multi-turn coding load whose conversations cannot all
# stay in VRAM, then count from the engine log (content-free): restores, size failures, prompt tokens read vs reused.
#   park-ab.sh <outdir> <cell> <turns> <reserve-mib> <tag>=<engine-bin> ...
set -u
OUT=$1; CELL=$2; TURNS=$3; RES=$4; shift 4
HOST=${HOST:-root@esnixi}; URL=${URL:-http://127.0.0.1:18177}
HERE=$(cd "$(dirname "$0")" && pwd); LOAD="$HERE/../inkling2-load/inkling2-load"
mkdir -p "$OUT"
for leg in "$@"; do
  tag=${leg%%=*}; bin=${leg#*=}
  ssh "$HOST" "bash /root/rf5-serve.sh stop >/dev/null; EXTRA='--vram-reserve-mib $RES ${EXTRA_ENGINE:-}' bash /root/rf5-serve.sh start pk$tag $bin BASALT_DSPARK_KV=nvfp4 ${ENGINE_ENV:-} | tail -1; date '+%m-%d %H:%M:%S' > /tmp/pk.t0"
  timeout 3000 "$LOAD" run --run-id "$tag" --endpoint "$URL" --model inkling-2-mini --cells "$CELL" --mix homog:coding --turns "$TURNS" \
    --max-tokens 256 --fill 0.9 --chars-per-token 2.997 --temperature 0 --think-ms 500 --out "$OUT/$tag" 2>&1 | tail -1 | sed "s/^/$tag /" | tee -a "$OUT/summary.txt"
  ssh "$HOST" 'L=/var/lib/inkling2-rtx/.cache/basalt/c0a9e786df107c28/engine.log; t0=$(cat /tmp/pk.t0); awk -v t="$t0" "substr(\$0,1,14)>=t" $L > /tmp/pk.log;
    echo "size_failures $(grep -ac "another size" /tmp/pk.log) restored_live $(grep -ac "restored .* (live)" /tmp/pk.log) restored_ckpt $(grep -ac "restored .* (checkpoint)" /tmp/pk.log) parked $(grep -ac "left VRAM to RAM" /tmp/pk.log) dropped $(grep -ac "(dropped)" /tmp/pk.log)";
    grep -a "basalt serve: prompt .* reused" /tmp/pk.log | awk "{for(i=1;i<=NF;i++){if(\$(i+1)==\"tokens\"&&\$(i+2)==\"=\")p+=\$i; if(\$(i+1)==\"reused\")r+=\$i; if(\$(i+1)==\"read\"&&\$(i+2)==\"in\"){rd+=\$i; ms+=\$(i+3)}}} END {printf \"prompt %d reused %d read %d read_ms %d\n\",p,r,rd,ms}";
    grep -a "size mismatch\|running state is" /tmp/pk.log | head -3 | cut -c1-200' | sed "s/^/$tag /" | tee -a "$OUT/summary.txt"
done
