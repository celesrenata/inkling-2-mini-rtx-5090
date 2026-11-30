#!/usr/bin/env bash
# Point the production unit at a Basalt binary with RATFIRE settings through a runtime drop-in (gone at reboot), restart,
# wait for health.  EXTRA='--spec 4' adds engine flags, EXTRA_ENV='K=V K2=V2' adds environment.
# Usage: ratfire-set.sh <basalt-binary> <stride> <msg> <slot_all>
# Rollback: rm /run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf; systemctl daemon-reload; systemctl restart inkling2-rtx
set -u
BIN=$1; STRIDE=${2:-2048}; MSG=${3:-2}; SLOTALL=${4:-0}
d=/run/systemd/system/inkling2-rtx.service.d
mkdir -p $d
EX=$(systemctl show inkling2-rtx -p ExecStart --value | grep -oE 'argv\[\]=[^;]*' | head -1 | sed 's/^argv\[\]=//' | sed 's/ --engine-bin .*//; s/ --prompt-cache 24.*//')
{
  echo "[Service]"
  echo "Environment=BASALT_CKPT_STRIDE=$STRIDE"
  echo "Environment=BASALT_CKPT_MSG=$MSG"
  echo "Environment=BASALT_CKPT_MSG_IDS=200000,200001,200002,200003"
  echo "Environment=BASALT_CKPT_SLOT_ALL=$SLOTALL"
  for kv in ${EXTRA_ENV:-}; do echo "Environment=$kv"; done
  echo "ExecStart="
  echo "ExecStart=$EX --engine-bin $BIN --prompt-cache 24 --checkpoint-pool-mib 8192 ${EXTRA:-}"
} > $d/ratfire-ckpt.conf
systemctl daemon-reload
systemctl reset-failed inkling2-rtx 2>/dev/null
systemctl restart --no-block inkling2-rtx
sleep 5
for i in $(seq 1 100); do sleep 3; { systemctl is-failed -q inkling2-rtx || [ "$(systemctl show -p SubState --value inkling2-rtx)" = auto-restart ]; } && { echo "FAILED to start:"; journalctl -u inkling2-rtx -n 5 -o cat | grep -i error; exit 1; }; curl -sf -m3 localhost:18081/health >/dev/null && { echo "up: bin=$(basename $(dirname $(dirname $BIN))) stride=$STRIDE msg=$MSG slot_all=$SLOTALL extra=${EXTRA:-} env=${EXTRA_ENV:-}"; exit 0; }; done
echo "NOT UP"; exit 1
