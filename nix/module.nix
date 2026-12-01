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
    # RATFIRE II NDKV: native pack, int8 drafter KV (patch 0042; needs ratfire.enginePackage = basalt-ratfire-dkv).
    # Engine readout 2026-11-30: 825,752 positions across 4 slots (206,438 a slot when all are full).
    "nvfp4f6-4x200k-dkv" = {
      args = [ "--kv" "nvfp4" "--parallel" "4" "--max-context" "204800" ];
      env = { BASALT_NVFP4_WRITER = "f6"; BASALT_NVFP4_READER = "d1"; BASALT_DSPARK_KV = "int8"; };
    };
    # RATFIRE II A-f6: the A-f6 pack (layers 20-23 NVFP4 from MXFP8, f6 rule) with int8 drafter KV (basalt-ratfire-dkv).
    # Engine readout 2026-11-30: 983,040 positions across 4 slots (245,760 a slot when all are full). Experimental: needs authorization.
    "nvfp4f6-4x240k-af6" = {
      args = [ "--kv" "nvfp4" "--parallel" "4" "--max-context" "245760" ];
      env = { BASALT_NVFP4_WRITER = "f6"; BASALT_NVFP4_READER = "d1"; BASALT_DSPARK_KV = "int8"; };
    };
    # RATFIRE II A-f6, six oversubscribed slots: 958,416 positions shared (159,736 a slot when all six are full; one slot
    # can reach 262,144). Overflow makes slots wait and moves idle conversations to RAM; measured no errors (docs/ratfire2-14).
    "nvfp4f6-6x256k-af6" = {
      args = [ "--kv" "nvfp4" "--parallel" "6" "--max-context" "262144" ];
      env = { BASALT_NVFP4_WRITER = "f6"; BASALT_NVFP4_READER = "d1"; BASALT_DSPARK_KV = "int8"; };
    };
    # RATFIRE Scurry: as nvfp4f6-6x256k-af6 with the drafter's full-attention cache in NVFP4 f6 (patch 0043; needs
    # ratfire.enginePackage = basalt-ratfire-dkv4). Engine readout 2026-11-30: 1,042,020 positions shared (173,670 a slot
    # when all six are full); four concurrent 254k sessions fit (docs/ratfire3-01-dspark-nvfp4.md).
    "nvfp4f6-6x256k-af6-dkv4" = {
      args = [ "--kv" "nvfp4" "--parallel" "6" "--max-context" "262144" ];
      env = { BASALT_NVFP4_WRITER = "f6"; BASALT_NVFP4_READER = "d1"; BASALT_DSPARK_KV = "nvfp4"; };
    };
    # RATFIRE Stampede P0: as nvfp4f6-6x256k-af6-dkv4 on the engine with patches 0048 + 0049 (the KV pool sized again after the load
    # from the card's free memory, the batch graphs under a byte budget; needs ratfire.enginePackage = basalt-ratfire-pool), and
    # 0050-0053 (parked conversations restore instead of re-reading, checkpoint pool keeps turn ends, graph cache makes room
    # before allocating; docs/ratfire4-02-stampede.md). Pair with conversationCacheMiB = 32768 so a reused slot parks its
    # conversation instead of dropping it.
    # Engine readout 2026-11-30 (28.09 GiB free at the plan): 1,081,296 positions shared (180,216 a slot when all six are full);
    # four whole 262,144-position slots fit (docs/ratfire4-01-million-positions.md). Spare kept: 1 GiB plus the graphs' 384 MiB
    # budget and 192 MiB of late buffers.
    "nvfp4f6-6x256k-af6-pool" = {
      args = [ "--kv" "nvfp4" "--parallel" "6" "--max-context" "262144" ];
      env = { BASALT_NVFP4_WRITER = "f6"; BASALT_NVFP4_READER = "d1"; BASALT_DSPARK_KV = "nvfp4"; };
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
  ratfireArgs = lib.optionals cfg.ratfire.enable [
    "--engine-bin" "${cfg.ratfire.enginePackage}/bin/basalt"
    "--prompt-cache" (toString cfg.ratfire.promptCache)
    "--checkpoint-pool-mib" (toString cfg.ratfire.checkpointPoolMiB)
  ];
  switchTool = pkgs.writeShellScriptBin "inkling2-engine-switch" ''
    export PATH=${lib.makeBinPath [ pkgs.coreutils pkgs.curl pkgs.gawk pkgs.gnugrep pkgs.gnused pkgs.util-linux pkgs.systemd ]}:$PATH
    export QWEN_UNIT=${cfg.switch.qwenUnit} INKLING_UNIT=inkling2-rtx.service
    export QWEN_URL=http://127.0.0.1:${toString cfg.switch.qwenPort} INKLING_URL=http://${if cfg.host == "::1" then "[::1]" else cfg.host}:${toString cfg.port}
    export QWEN_MODEL=${cfg.switch.qwenModel} INKLING_MODEL=${cfg.switch.inklingModel}
    export LOCK=${cfg.gpuLockFile} STATE=/var/lib/inkling2-rtx/engine-switch.state DRAIN_TIMEOUT=${toString cfg.switch.drainTimeoutSec}
    export OMNIROUTE_URL=${if cfg.switch.omnirouteUrl == null then "" else cfg.switch.omnirouteUrl}
    export OMNIROUTE_KEY_FILE=${if cfg.switch.omnirouteKeyFile == null then "" else cfg.switch.omnirouteKeyFile}
    export QWEN_CONNECTIONS="${lib.concatStringsSep " " cfg.switch.qwenConnections}" INKLING_CONNECTIONS="${lib.concatStringsSep " " cfg.switch.inklingConnections}"
    exec ${pkgs.bash}/bin/bash ${../tools/inkling2-gpu/engine-switch.sh} "$@"
  '';
in
{
  options.services.inkling2-rtx = {
    enable = mkEnableOption "Basalt serving Inkling 2 Mini on the RTX 5090 (skeleton, not started on boot)";
    package = mkOption {
      type = types.package;
      default = self.packages.${pkgs.stdenv.hostPlatform.system}.inkling2-candidate;
      defaultText = "inkling2-candidate package of this flake";
      description = "Package providing the inkling2-* wrappers. The default is the frozen canary candidate: the pinned Basalt with patches 0001-0006, 0010-0029 and 0201 (nix/kivi.nix, attr basalt-candidate). The plain `inkling2` attr is the unpatched pin.";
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
    promptAttention = mkOption {
      type = types.enum [ "fp8" "f16" ];
      default = "fp8";
      description = "BASALT_PROMPT_ATTN (patch 0201): fp8 = block-scaled FP8 prompt attention (the canary's performance setting; 14% faster than f16 in the full3 screen, quality gates passed); f16 = the conservative diagnostic option.";
    };
    ratfire = {
      enable = mkEnableOption "the adopted RATFIRE production settings (checkpoint reuse, U=3 expert staging, batch speculation 1..7), replacing the runtime drop-in /run/systemd/system/inkling2-rtx.service.d/ratfire-ckpt.conf";
      enginePackage = mkOption {
        type = types.package;
        default = self.packages.${pkgs.stdenv.hostPlatform.system}.basalt-ratfire-spec;
        defaultText = "basalt-ratfire-spec package of this flake";
        description = "Basalt build passed as --engine-bin: the frozen candidate plus patches 0036, 0037, 0039 and 0041 (flake attr basalt-ratfire-spec). An experimental build needs its own attr and identity; never reuse this one.";
      };
      promptCache = mkOption { type = types.ints.positive; default = 24; description = "--prompt-cache entries."; };
      checkpointPoolMiB = mkOption { type = types.ints.positive; default = 8192; description = "--checkpoint-pool-mib. Page-locked host memory, not VRAM."; };
      environment = mkOption {
        type = types.attrsOf types.str;
        default = {
          BASALT_CKPT_STRIDE = "2048";
          BASALT_CKPT_MSG = "2";
          BASALT_CKPT_MSG_IDS = "200000,200001,200002,200003";
          BASALT_CKPT_SLOT_ALL = "1";
          BASALT_XT_U = "3";
          BASALT_BATCH_SPEC_MIN = "1";
          BASALT_BATCH_SPEC_MAX = "7";
        };
        description = "RATFIRE environment, equal to the 2026-11-30 production drop-in. Override single keys with mkForce.";
      };
    };
    switch = {
      enable = mkEnableOption "the inkling2-engine-switch command (drain-first Qwen <-> Inkling switching with rollback; never run by a unit)";
      qwenUnit = mkOption { type = types.str; default = "qwen27b.service"; description = "The production Qwen unit."; };
      qwenPort = mkOption { type = types.port; default = 8010; description = "Qwen's loopback port."; };
      qwenModel = mkOption { type = types.str; default = "qwen3.8-27b-nvfp4"; description = "Model id Qwen must report on /v1/models after a switch back."; };
      inklingModel = mkOption { type = types.str; default = "inkling-2-mini"; description = "Model id Inkling must report on /v1/models (empty: any)."; };
      drainTimeoutSec = mkOption { type = types.ints.positive; default = 900; description = "How long a switch waits for the outgoing engine's active and queued requests to finish before it reports blocked (nothing is stopped)."; };
      omnirouteUrl = mkOption { type = types.nullOr types.str; default = null; description = "OmniRoute base URL whose management API switches routing (PATCH /api/providers/<id> isActive). null: routing is not managed and a switch is refused unless NO_ROUTING=1."; };
      omnirouteKeyFile = mkOption { type = types.nullOr types.str; default = null; description = "File holding an OmniRoute management key (never put the key in the configuration)."; };
      qwenConnections = mkOption { type = types.listOf types.str; default = [ ]; description = "OmniRoute provider connection ids of the Qwen engine."; };
      inklingConnections = mkOption { type = types.listOf types.str; default = [ ]; description = "OmniRoute provider connection ids of the Inkling engine."; };
    };
    modelAlias = mkOption {
      type = types.str;
      default = "inkling-2-mini";
      description = "The model id the server lists and expects (--alias). Without it the id is the display name \"Inkling 2 Mini\", which is not a usable OmniRoute model id.";
    };
    extraArgs = mkOption {
      type = types.listOf types.str;
      default = [ ];
      description = "Extra arguments for inkling2-api (serve.server).";
    };
  };
  config = mkIf cfg.enable {
    assertions = [
      { assertion = !(lib.elem cfg.profile [ "nvfp4f6-4x200k-dkv" "nvfp4f6-4x240k-af6" "nvfp4f6-6x256k-af6" ]) || (cfg.ratfire.enable && lib.hasInfix "ratfire-dkv" (toString cfg.ratfire.enginePackage.name or ""));
        message = "services.inkling2-rtx: the -dkv/-af6 profiles need ratfire.enable and ratfire.enginePackage = basalt-ratfire-dkv (patch 0042)."; }
      { assertion = cfg.profile != "nvfp4f6-6x256k-af6-pool" || (cfg.ratfire.enable && lib.hasInfix "ratfire-pool" (toString cfg.ratfire.enginePackage.name or ""));
        message = "services.inkling2-rtx: nvfp4f6-6x256k-af6-pool needs ratfire.enable and ratfire.enginePackage = basalt-ratfire-pool (patches 0048, 0049)."; }
      { assertion = cfg.profile != "nvfp4f6-6x256k-af6-dkv4" || (cfg.ratfire.enable && lib.hasInfix "ratfire-dkv4" (toString cfg.ratfire.enginePackage.name or ""));
        message = "services.inkling2-rtx: nvfp4f6-6x256k-af6-dkv4 needs ratfire.enable and ratfire.enginePackage = basalt-ratfire-dkv4 (patch 0043)."; }
      { assertion = builtins.elem cfg.host loopback; message = "services.inkling2-rtx.host must be loopback (127.0.0.1 or ::1)."; }
      { assertion = cfg.port != 0; message = "services.inkling2-rtx.port must be set; no port has been chosen."; }
      { assertion = cfg.modelPath != ""; message = "services.inkling2-rtx.modelPath must be set."; }
      { assertion = !(lib.hasPrefix "/home/" cfg.modelPath || lib.hasPrefix "/root/" cfg.modelPath);
        message = "services.inkling2-rtx.modelPath must live outside /home and /root (the unit runs with ProtectHome); e.g. /var/lib/vllm/models."; }
      { assertion = !cfg.switch.enable || (cfg.switch.omnirouteUrl == null) == (cfg.switch.omnirouteKeyFile == null);
        message = "services.inkling2-rtx.switch: give omnirouteUrl and omnirouteKeyFile together (or neither)."; }
    ];
    environment.systemPackages = lib.optional cfg.switch.enable switchTool;
    systemd.services.inkling2-rtx = {
      description = "Inkling 2 Mini on RTX 5090 (Basalt)";
      wantedBy = [ ];
      startLimitIntervalSec = 600;
      startLimitBurst = 5;
      requires = [ "arcane-gpu-lock.service" ];
      after = [ "arcane-gpu-lock.service" "network.target" ];
      # the server keeps its engine log and caches under $HOME; the unit's StateDirectory is the only writable place
      environment = { ARCANE_GPU_LOCK = cfg.gpuLockFile; HOME = "/var/lib/inkling2-rtx"; XDG_CACHE_HOME = "/var/lib/inkling2-rtx/cache"; }
        // prof.env
        // lib.optionalAttrs cfg.ratfire.enable cfg.ratfire.environment
        // { BASALT_PROMPT_ATTN = cfg.promptAttention; }
        // lib.optionalAttrs (cfg.promptQuantum > 0) { BASALT_PROMPT_QUANTUM = toString cfg.promptQuantum; };
      serviceConfig = {
        User = cfg.user;
        Group = cfg.group;
        ExecStart = ''
          ${launcher} ${cfg.package}/bin/inkling2-api --model ${cfg.modelPath} --host ${cfg.host} --port ${toString cfg.port} --alias ${cfg.modelAlias} ${lib.escapeShellArgs (prof.args ++ parkArgs ++ ratfireArgs ++ cfg.extraArgs)}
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
        StateDirectoryMode = "0750";
        UMask = "0027";
        LimitCORE = 0;
        # a start while another engine holds the lease waits on the flock launcher and times out after readyTimeoutSec;
        # it never stops the other engine (that is inkling2-engine-switch's job)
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
