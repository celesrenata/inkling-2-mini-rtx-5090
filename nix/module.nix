# services.inkling2-rtx: Basalt's server for Inkling 2 Mini on the RTX 5090. Skeleton: disabled by default, no
# wantedBy, loopback only. It follows the lease convention of the host's qwen3-engine.nix (arcane-gpu-lock.service +
# an exclusive flock on /run/arcane-gpu/5090.lock around the server).
{ self }:
{ config, lib, pkgs, ... }:
let
  cfg = config.services.inkling2-rtx;
  inherit (lib) mkOption mkEnableOption mkIf types;
  loopback = [ "127.0.0.1" "::1" ];
  launcher =
    if cfg.gpuLaunch != null
    # host convention: gpu_launch.py takes the lease from ARCANE_GPU_LOCK, then execs the command
    then "${pkgs.python3}/bin/python3 ${cfg.gpuLaunch}"
    # documented fallback when the host launcher is not supplied
    else "${pkgs.util-linux}/bin/flock --exclusive ${cfg.gpuLockFile}";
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
      default = 0;
      description = "Listen port. 0 means not chosen; enabling the service requires a real port.";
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
      requires = [ "arcane-gpu-lock.service" ];
      after = [ "arcane-gpu-lock.service" "network.target" ];
      environment.ARCANE_GPU_LOCK = cfg.gpuLockFile;
      serviceConfig = {
        User = cfg.user;
        Group = cfg.group;
        ExecStart = ''
          ${launcher} ${cfg.package}/bin/inkling2-api --model ${cfg.modelPath} --host ${cfg.host} --port ${toString cfg.port} ${lib.escapeShellArgs cfg.extraArgs}
        '';
        Restart = "no";
        IPAddressAllow = "localhost";
        IPAddressDeny = "any";
        NoNewPrivileges = true;
        ProtectHome = true;
        ProtectSystem = "strict";
      };
    };
  };
}
