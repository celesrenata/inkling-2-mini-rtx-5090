# services.inkling2-rtx: Basalt's server for Inkling 2 Mini on the RTX 5090. Skeleton: disabled by default, no
# wantedBy, loopback only. It follows the lease convention of the host's qwen3-engine.nix (arcane-gpu-lock.service +
# an exclusive flock on /run/arcane-gpu/5090.lock around the server).
{ self }:
{ config, lib, pkgs, ... }:
let
  cfg = config.services.inkling2-rtx;
  inherit (lib) mkOption mkEnableOption mkIf types;
  loopback = [ "127.0.0.1" "::1" ];
  healthUrl = "http://${if cfg.host == "::1" then "[::1]" else cfg.host}:${toString cfg.port}/health";
  launcher =
    if cfg.gpuLaunch != null
    # host convention: gpu_launch.py takes the lease from ARCANE_GPU_LOCK, then execs the command
    then "${pkgs.python3}/bin/python3 ${cfg.gpuLaunch}"
    # documented fallback when the host launcher is not supplied
    else "${pkgs.util-linux}/bin/flock --exclusive ${cfg.gpuLockFile}";
  # Qualified serving profiles (docs/execution-ledger.md): engine words and environment per profile.
  profiles = {
    # NVFP4 KV, writer f6, reader d1: 4 slots x 163,840 positions (B4: the pool holds exactly 4 x 163,840 with DSpark on).
    "nvfp4f6-4x160k" = {
      args = [ "--kv" "nvfp4" "--parallel" "4" "--max-context" "163840" ];
      env = { BASALT_NVFP4_WRITER = "f6"; BASALT_NVFP4_READER = "d1"; };
    };
    # fp8 fallback: 4 slots x 122,880 (B4: 124,928 positions a slot when all four are full).
    "fp8-4x120k" = {
      args = [ "--kv" "fp8" "--parallel" "4" "--max-context" "122880" ];
      env = { };
    };
  };
  prof = if cfg.profile == null then { args = [ ]; env = { }; } else profiles.${cfg.profile};
  parkArgs = lib.optionals (cfg.conversationCacheMiB > 0) [
    "--conversation-cache-mib" (toString cfg.conversationCacheMiB)
    "--conversation-cache-slots" (toString cfg.conversationCacheSlots)
  ];
in
{
  options.services.inkling2-rtx = {
    enable = mkEnableOption "Basalt serving Inkling 2 Mini on the RTX 5090 (skeleton, not started on boot)";
    package = mkOption {
      type = types.package;
      default = self.packages.${pkgs.stdenv.hostPlatform.system}.inkling2;
      defaultText = "inkling2 package of this flake";
      description = "Package providing the inkling2-* wrappers.";
    };
    modelPath = mkOption {
      type = types.str;
      default = "";
      description = "Path of the .basalt model file. No default and nothing is fetched.";
    };
    host = mkOption {
      type = types.str;
      default = "127.0.0.1";
      description = "Listen address. Asserted to be loopback.";
    };
    port = mkOption {
      type = types.port;
      default = 18081;
      description = "Listen port (default 18081, checked free on esnixi 2026-11-29; 18080 is used by ad-hoc Basalt test servers). 0 is refused.";
    };
    gpuLockFile = mkOption {
      type = types.str;
      default = "/run/arcane-gpu/5090.lock";
      description = "The 5090 lease file.";
    };
    gpuLaunch = mkOption {
      type = types.nullOr types.path;
      default = null;
      description = "The host's gpu_launch.py. When null the unit falls back to util-linux flock on gpuLockFile.";
    };
    user = mkOption { type = types.str; default = "vllm"; description = "Existing account to run as."; };
    group = mkOption { type = types.str; default = "vllm"; description = "Existing group to run as."; };
    readyTimeoutSec = mkOption {
      type = types.ints.positive;
      default = 600;
      description = "Start timeout and /health wait in seconds (covers the lease wait and the model load).";
    };
    profile = mkOption {
      type = types.nullOr (types.enum (builtins.attrNames profiles));
      default = null;
      description = "Qualified serving profile (KV format, slots, context, environment). null: none, only extraArgs.";
    };
    conversationCacheMiB = mkOption {
      type = types.ints.unsigned;
      default = 0;
      description = "Host RAM for parked conversations (--conversation-cache-mib; 0 = off, Basalt's default). Parking restore was checked exact for fp8 and NVFP4 f6 (2026-11-29); a 57K-token NVFP4 conversation takes about 2.7 GB.";
    };
    conversationCacheSlots = mkOption {
      type = types.ints.positive;
      default = 16;
      description = "At most this many parked conversations (--conversation-cache-slots).";
    };
    promptQuantum = mkOption {
      type = types.ints.unsigned;
      default = 4096;
      description = "BASALT_PROMPT_QUANTUM (patch 0025): a batch admission reads its prompt in pieces of this many tokens with the running slots' rounds between them. 0 = off. Default 4096 (2026-11-29: longest decoder gap during a 282K-char prefill 0.41 s vs 5.88 s off; long-prompt TTFT +14%; 4x128K TTFT p50 -31%, aggregate decode -3%; tokens identical).";
    };
    extraArgs = mkOption {
      type = types.listOf types.str;
      default = [ ];
      description = "Extra arguments for inkling2-api (serve.server).";
    };
  };
  config = mkIf cfg.enable {
    assertions = [
      { assertion = builtins.elem cfg.host loopback; message = "services.inkling2-rtx.host must be loopback (127.0.0.1 or ::1)."; }
      { assertion = cfg.port != 0; message = "services.inkling2-rtx.port must be set; no port has been chosen."; }
      { assertion = cfg.modelPath != ""; message = "services.inkling2-rtx.modelPath must be set."; }
    ];
    systemd.services.inkling2-rtx = {
      description = "Inkling 2 Mini on RTX 5090 (Basalt)";
      wantedBy = [ ];
      startLimitIntervalSec = 600;
      startLimitBurst = 5;
      requires = [ "arcane-gpu-lock.service" ];
      after = [ "arcane-gpu-lock.service" "network.target" ];
      environment = { ARCANE_GPU_LOCK = cfg.gpuLockFile; }
        // prof.env
        // lib.optionalAttrs (cfg.promptQuantum > 0) { BASALT_PROMPT_QUANTUM = toString cfg.promptQuantum; };
      serviceConfig = {
        User = cfg.user;
        Group = cfg.group;
        ExecStart = ''
          ${launcher} ${cfg.package}/bin/inkling2-api --model ${cfg.modelPath} --host ${cfg.host} --port ${toString cfg.port} ${lib.escapeShellArgs (prof.args ++ parkArgs ++ cfg.extraArgs)}
        '';
        # readiness: the unit is active only once Basalt's /health answers (curl fails after readyTimeoutSec)
        ExecStartPost = "${pkgs.curl}/bin/curl --silent --fail --output /dev/null --retry 1000 --retry-delay 2 --retry-connrefused --retry-max-time ${toString cfg.readyTimeoutSec} ${healthUrl}";
        TimeoutStartSec = cfg.readyTimeoutSec;
        # graceful shutdown: SIGTERM first, SIGKILL only after the grace period
        KillSignal = "SIGTERM";
        TimeoutStopSec = 60;
        # restart after a crash only; a clean stop stays stopped. Each restart re-takes the lease.
        Restart = "on-failure";
        RestartSec = 10;
        # logs go to the journal under a fixed identifier
        SyslogIdentifier = "inkling2-rtx";
        StateDirectory = "inkling2-rtx";
        ReadWritePaths = [ (builtins.dirOf cfg.gpuLockFile) ];
        PrivateTmp = true;
        IPAddressAllow = "localhost";
        IPAddressDeny = "any";
        NoNewPrivileges = true;
        ProtectHome = true;
        ProtectSystem = "strict";
      };
    };
  };
}
