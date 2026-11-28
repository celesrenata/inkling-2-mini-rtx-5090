# Evaluation-only checks of the NixOS module. Nothing is activated; the toplevel is never built.
{ self, nixpkgs, pkgs, system }:
let
  lib = nixpkgs.lib;
  evalWith = extra: nixpkgs.lib.nixosSystem {
    inherit system;
    modules = [
      self.nixosModules.default
      ({ lib, ... }: {
        boot.loader.grub.enable = false;
        fileSystems."/" = { device = "none"; fsType = "tmpfs"; };
        system.stateVersion = "25.11";
        users.users.vllm = { isSystemUser = true; group = "vllm"; };
        users.groups.vllm = { };
        systemd.services.arcane-gpu-lock.serviceConfig.ExecStart = "/bin/true"; # stand-in for the host unit
      } // extra)
    ];
  };
  off = evalWith { };
  on = evalWith { services.inkling2-rtx = { enable = true; port = 18080; modelPath = "/nonexistent/model.basalt"; }; };
  bad = evalWith { services.inkling2-rtx = { enable = true; port = 18080; modelPath = "/x"; host = "0.0.0.0"; }; };
  svc = on.config.systemd.services.inkling2-rtx;
  failed = cfg: lib.filter (a: !a.assertion) cfg.config.assertions;
  evalOk =
    !(off.config.systemd.services ? inkling2-rtx)
    && svc.wantedBy == [ ]
    && lib.hasInfix "127.0.0.1" svc.serviceConfig.ExecStart
    && lib.hasInfix "/run/arcane-gpu/5090.lock" svc.serviceConfig.ExecStart
    && svc.serviceConfig.IPAddressDeny == "any"
    && failed on == [ ]
    && lib.length (failed bad) == 1; # host = 0.0.0.0 trips exactly the loopback assertion
in
pkgs.runCommand "inkling2-module-eval" { } ''
  ${if evalOk then "echo ok" else "echo module eval assertions failed; exit 1"} > $out
''
