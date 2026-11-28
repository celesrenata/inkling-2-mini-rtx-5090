# Wrapper names for the Basalt programs. Each one maps to something Basalt really builds or ships; nothing is invented.
#   inkling2-infer  = bin/basalt            (CLI, src/program/generate.cpp; `--serve` is its stdin/stdout engine mode)
#   inkling2-bench  = bin/basalt-bench      (finds data/bench from the install layout, or takes --fixtures)
#   inkling2-probe  = bin/basalt-probe
#   inkling2-api    = python -m serve.server --engine-bin bin/basalt   (OpenAI/Anthropic server, serve/server.py)
#   inkling2-parity = the GPU parity binaries from the tests build; refuses unless INKLING2_ALLOW_GPU=1 and the lock is held
# There is no inkling2-memory-plan: Basalt's basalt-plan exists only in the qwen4exp build, and `--gpu-plan` only
# prints the --gpu/--gpu-mode/--gpu-share choice. See docs/build-log.md.
{ lib, writeShellScriptBin, symlinkJoin, python3, basalt, basaltTests, util-linux }:
let
  pyEnv = python3.withPackages (ps: with ps; [ numpy jinja2 markupsafe regex pyyaml tqdm pillow psutil pypdf ]);
  infer = writeShellScriptBin "inkling2-infer" ''exec ${basalt}/bin/basalt "$@"'';
  bench = writeShellScriptBin "inkling2-bench" ''exec ${basalt}/bin/basalt-bench "$@"'';
  probe = writeShellScriptBin "inkling2-probe" ''exec ${basalt}/bin/basalt-probe "$@"'';
  api = writeShellScriptBin "inkling2-api" ''
    cd ${basalt}
    exec ${pyEnv}/bin/python -m serve.server --engine-bin ${basalt}/bin/basalt "$@"
  '';
  parity = writeShellScriptBin "inkling2-parity" ''
    if [ "''${INKLING2_ALLOW_GPU:-}" != 1 ]; then
      echo "inkling2-parity: needs the GPU; set INKLING2_ALLOW_GPU=1. It takes the 5090 lock (ARCANE_GPU_LOCK, default /run/arcane-gpu/5090.lock) without waiting" >&2
      exit 2
    fi
    lock="''${ARCANE_GPU_LOCK:-/run/arcane-gpu/5090.lock}"
    rc=0
    for t in inkling2_kv_int8_parity inkling2_kernels_parity inkling2_experts_parity; do
      ${util-linux}/bin/flock --exclusive --nonblock "$lock" ${basaltTests}/bin/$t || rc=$?
    done
    exit $rc
  '';
in
symlinkJoin {
  name = "inkling2-wrappers";
  paths = [ infer bench probe api parity ];
}
