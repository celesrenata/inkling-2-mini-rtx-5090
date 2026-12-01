#!/usr/bin/env bash
# Host side (root), RATFIRE Stampede P1: the hand-run private-port server (rf5-serve.sh, port 18177) with its engine under
# `nsys launch` (session "rf", CUDA + NVTX, graph nodes traced). inkling2-rtx must be stopped (rf5-serve.sh does not touch it).
#   prof-serve.sh up <tag> <engine-bin> [K=V ...]    start; capture with: prof-serve.sh cap <name> <seconds>
#   prof-serve.sh cap <name> <seconds>              one capture window -> /var/lib/inkling2-rtx/prof/<name>.{nsys-rep,sqlite}
#   prof-serve.sh down                              stop the server
set -u
NSYS=/nix/store/sas94gbhj8nwgl3a6k8f8fgibaqm1jiq-cuda13.4-nsight_systems-2026.3.2.476/target-linux-x64/nsys   # GC-rooted at /root/prof/gcroots/nsys
P=/var/lib/inkling2-rtx/prof; mkdir -p $P; chown vllm:vllm $P
case $1 in
up)
  TAG=$2; BIN=$3; shift 3
  cat > $P/engine.sh <<EOF
#!/usr/bin/env bash
case " \$* " in *" --serve "*) ;; *) exec $BIN "\$@";; esac
exec $NSYS launch --session-new=rf -t cuda,nvtx --cuda-graph-trace=node --wait=all $BIN "\$@"
EOF
  # the server reads the engine's flags from the binary's bytes (serve/config.py engine_flags_of): list them here
  echo "# $(grep -aoE -- '--[a-z0-9][a-z0-9-]*' $BIN | sort -u | tr '\n' ' ')" >> $P/engine.sh
  chmod 755 $P/engine.sh
  bash /root/rf5-serve.sh start $TAG $P/engine.sh "$@";;
cap)
  runuser -u vllm -- $NSYS start --session=rf -o $P/$2 -f true >/dev/null
  sleep $3
  runuser -u vllm -- $NSYS stop --session=rf >/dev/null
  runuser -u vllm -- $NSYS export -t sqlite -f true -o $P/$2.sqlite $P/$2.nsys-rep >/dev/null 2>&1
  ls -la $P/$2.sqlite;;
down)
  bash /root/rf5-serve.sh stop;;
esac
