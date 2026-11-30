#!/usr/bin/env bash
# Point the production unit at a Basalt binary with RATFIRE settings through a runtime drop-in (gone at reboot), restart,
# wait for health.  EXTRA='--spec 4' adds engine flags.  Usage: ratfire-set.sh <basalt-binary> <stride> <msg> <slot_all>
# Rollback: rm /run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf; systemctl daemon-reload; systemctl restart inkling2-rtx
set -u
BIN=$1; STRIDE=${2:-2048}; MSG=${3:-2}; SLOTALL=${4:-0}
d=/run/systemd/system/inkling2-rtx.service.d
mkdir -p $d
EX=$(systemctl show inkling2-rtx -p ExecStart --value | grep -oE 'argv\[\]=[^;]*' | head -1 | sed 's/^argv\[\]=//' | sed 's/ --engine-bin .*//; s/ --prompt-cache 24.*//')
printf '[Service]\nEnvironment=BASALT_CKPT_STRIDE=%s\nEnvironment=BASALT_CKPT_MSG=%s\nEnvironment=BASALT_CKPT_MSG_IDS=200000,200001,200002,200003\nEnvironment=BASALT_CKPT_SLOT_ALL=%s\nExecStart=\nExecStart=%s --engine-bin %s --prompt-cache 24 --checkpoint-pool-mib 8192 %s\n' "$STRIDE" "$MSG" "$SLOTALL" "$EX" "$BIN" "${EXTRA:-}" > $d/ratfire-ckpt.conf
systemctl daemon-reload
systemctl reset-failed inkling2-rtx 2>/dev/null
systemctl restart --no-block inkling2-rtx
for i in $(seq 1 100); do sleep 3; curl -sf -m3 localhost:18081/health >/dev/null && { echo "up after $((i*3)) s: stride=$STRIDE msg=$MSG slot_all=$SLOTALL extra=${EXTRA:-}"; exit 0; }; done
echo "NOT UP"; exit 1
