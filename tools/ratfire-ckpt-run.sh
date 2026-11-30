#!/usr/bin/env bash
# RATFIRE checkpoint parity driver, run as root on the GPU host. Usage: ratfire-ckpt-run.sh <basalt-binary> <stride>
# Temporarily overrides the production unit through a runtime drop-in (gone at reboot), runs cold then warm, compares.
set -u
BIN=$1
STRIDE=${2:-2048}
CHARS=${CHARS:-120000}
d=/run/systemd/system/inkling2-rtx.service.d
EX=$(systemctl show inkling2-rtx -p ExecStart --value | grep -oE 'argv\[\]=[^;]*' | head -1 | sed 's/^argv\[\]=//' | sed 's/ --engine-bin .*//; s/ --prompt-cache 24.*//')
printf '[Service]\nEnvironment=BASALT_CKPT_STRIDE=%s\nExecStart=\nExecStart=%s --engine-bin %s --prompt-cache 24 --checkpoint-pool-mib 8192\n' "$STRIDE" "$EX" "$BIN" > $d/ratfire-ckpt.conf
cp /nix/store/*-python3.14-env/lib/python3.14/site-packages/serve/service.py /tmp/ratfire-src.txt 2>/dev/null || cat /root/*.py > /tmp/ratfire-src.txt
up() { systemctl daemon-reload; systemctl restart --no-block inkling2-rtx; for i in $(seq 1 100); do sleep 3; curl -sf -m3 localhost:18081/health >/dev/null && return 0; done; return 1; }
up && echo up1
python3 /root/ratfire-ckpt-parity.py --phase cold --chars $CHARS --out /root/pc-cold.json
up && echo up2
python3 /root/ratfire-ckpt-parity.py --phase warm --chars $CHARS --out /root/pc-warm.json
python3 /root/ratfire-ckpt-parity.py --compare /root/pc-cold.json /root/pc-warm.json
L=$(ls -t /var/lib/inkling2-rtx/.cache/basalt/*/engine.log | head -1)
grep -E 'cache lookup|checkpoint kept|checkpoint pool|prompt [0-9]+ tokens' "$L" | tail -14 | cut -c1-230
