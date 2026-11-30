#!/usr/bin/env bash
# Switch production inkling2-rtx to A-f6 (authorized 2026-11-30) through the runtime drop-in, with one automatic rollback.
# Run as root on esnixi.   deploy-af6.sh apply | rollback <backupdir>
# Non-persistent like the RATFIRE drop-in it replaces: a reboot returns to the frozen unit (see docs/ratfire2-recommendation.md).
set -u
UNIT=inkling2-rtx; D=/run/systemd/system/$UNIT.service.d; F=$D/ratfire-ckpt.conf
ENGINE=/nix/store/5bk2sk44gzf73xyp6189bq5biq36a2ir-basalt-inkling2-ratfire-dkv-0.5.7/bin/basalt
MODEL=/var/lib/vllm/models/ratfire2-A-f6-allnvfp4-dspark.basalt
SHA=1edb0b9a2a0b5b0f36cffe37c09f62ade793aeee90b5a6366aa3d0f1d9f050e9
CTX=245760
healthy() { curl -sf -m3 localhost:18081/health; }
wait_up() { for _ in $(seq 1 200); do sleep 3; systemctl is-failed -q $UNIT && return 1; healthy >/dev/null && return 0; done; return 1; }
restart() { systemctl daemon-reload; systemctl restart --no-block $UNIT; wait_up; }
case ${1:-} in
apply)
  [ -x "$ENGINE" ] || { echo "engine missing"; exit 1; }
  echo "$SHA  $MODEL" | sha256sum -c --quiet - || { echo "model sha mismatch"; exit 1; }
  "$ENGINE" --help 2>&1 | grep -q -- --checkpoint-pool-mib || { echo "engine flags check failed"; exit 1; }
  ls $D/zz-experiment-*.conf >/dev/null 2>&1 && { echo "an experiment drop-in is present; refusing"; exit 1; }
  n=$(journalctl -u $UNIT --since "-10min" -o cat --no-pager | grep -c '^Starting '); [ "$n" -le 3 ] || { echo "start-limit headroom: $n"; exit 1; }
  B=/var/lib/inkling2-rtx/ratfire2/prod-backup-$(date +%Y%m%d-%H%M%S); mkdir -p $B; cp -p $F $B/ratfire-ckpt.conf; systemctl cat $UNIT > $B/unit-cat.txt
  old=$(grep '^ExecStart=/' $F)
  new=$(printf '%s' "$old" | sed -E "s# --model [^ ]+# --model $MODEL#; s# --engine-bin [^ ]+# --engine-bin $ENGINE#; s# --max-context [0-9]+# --max-context $CTX#")
  { grep '^\[Service\]\|^Environment=' $F; echo "Environment=BASALT_DSPARK_KV=int8"; echo "ExecStart="; echo "$new"; } > $F.new
  grep -q -- "--model $MODEL" $F.new && grep -q -- "--engine-bin $ENGINE" $F.new && grep -q -- "--max-context $CTX" $F.new || { echo "drop-in rewrite failed"; rm -f $F.new; exit 1; }
  mv $F.new $F; echo "backup: $B"
  if restart; then echo "UP: $(healthy)"; journalctl -u $UNIT --since "-3min" -o cat --no-pager | grep -a "slots" | tail -1; exit 0; fi
  echo "A-f6 did not come up; rolling back once"; cp -p $B/ratfire-ckpt.conf $F
  systemctl is-failed -q $UNIT && systemctl reset-failed $UNIT
  restart && echo "ROLLED BACK: $(healthy)" || echo "ROLLBACK NOT READY: inspect journalctl -u $UNIT"; exit 1;;
rollback)
  B=${2:?backupdir}; cp -p $B/ratfire-ckpt.conf $F; systemctl is-failed -q $UNIT && systemctl reset-failed $UNIT
  restart && echo "ROLLED BACK: $(healthy)" || { echo "ROLLBACK NOT READY"; exit 1; };;
*) sed -n 2,4p "$0"; exit 2;;
esac
