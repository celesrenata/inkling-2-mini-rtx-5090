#!/usr/bin/env bash
# Start the production server by hand with its engine under `nsys launch` (session "rf"), production settings plus the
# RATFIRE drop-in settings.  The systemd unit is stopped first and restarted by ratfire-prof-down.sh.
# Capture windows: nsys start --session=rf -o /root/prof/NAME ; ... ; nsys stop --session=rf
set -eu
NSYS=/nix/store/sas94gbhj8nwgl3a6k8f8fgibaqm1jiq-cuda13.4-nsight_systems-2026.3.2.476/target-linux-x64/nsys
BIN=${BIN:-/nix/store/qfx3fm39kv04b3a0nw01mzdr9az0akap-basalt-inkling2-ratfire-0.5.7/bin/basalt}
mkdir -p /root/prof
cat > /root/prof/engine.sh <<EOF
#!/usr/bin/env bash
case " \$* " in *" --serve "*) ;; *) exec $BIN "\$@";; esac
exec $NSYS launch --session-new=rf -t cuda,nvtx --cuda-graph-trace=node --wait=all $BIN "\$@"
EOF
# the server reads the engine's flags from the binary's bytes (serve/config.py engine_flags_of): list them here
echo "# $(grep -aoE -- '--[a-z0-9][a-z0-9-]*' $BIN | sort -u | tr '\n' ' ')" >> /root/prof/engine.sh
chmod +x /root/prof/engine.sh
systemctl stop inkling2-rtx
EX=$(systemctl show inkling2-rtx -p ExecStart --value | grep -oE 'argv\[\]=[^;]*' | head -1 | sed 's/^argv\[\]=//' | sed 's/ --engine-bin .*//; s/ --prompt-cache 24.*//')
export ARCANE_GPU_LOCK=/run/arcane-gpu/5090.lock BASALT_NVFP4_READER=d1 BASALT_NVFP4_WRITER=f6 BASALT_PROMPT_ATTN=fp8 BASALT_PROMPT_QUANTUM=4096
export BASALT_CKPT_STRIDE=2048 BASALT_CKPT_MSG=2 BASALT_CKPT_MSG_IDS=200000,200001,200002,200003 BASALT_CKPT_SLOT_ALL=1
export HOME=/root/prof/home XDG_CACHE_HOME=/root/prof/home/cache
mkdir -p $HOME
nohup $EX --engine-bin /root/prof/engine.sh --prompt-cache 24 --checkpoint-pool-mib 8192 > /root/prof/server.log 2>&1 &
echo $! > /root/prof/server.pid
for i in $(seq 1 120); do sleep 3; curl -sf -m3 localhost:18081/health >/dev/null && { echo "up after $((i*3)) s"; break; }; done
curl -s -m120 localhost:18081/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"inkling-2-mini","messages":[{"role":"user","content":"hi"}],"max_tokens":8}' | head -c 200; echo
