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
  on = evalWith { services.inkling2-rtx = { enable = true; port = 18081; modelPath = "/nonexistent/model.basalt"; }; };
  bad = evalWith { services.inkling2-rtx = { enable = true; port = 18081; modelPath = "/x"; host = "0.0.0.0"; }; };
  prof = evalWith { services.inkling2-rtx = { enable = true; modelPath = "/var/lib/vllm/models/inkling.basalt"; profile = "nvfp4f6-4x160k";
                                              conversationCacheMiB = 24576; conversationCacheSlots = 8; promptQuantum = 4096; }; };
  psvc = prof.config.systemd.services.inkling2-rtx;
  profOk =
    lib.hasInfix "--kv nvfp4 --parallel 4 --max-context 163840" psvc.serviceConfig.ExecStart
    && lib.hasInfix "--conversation-cache-mib 24576 --conversation-cache-slots 8" psvc.serviceConfig.ExecStart
    && lib.hasInfix "18081" psvc.serviceConfig.ExecStart
    && psvc.environment.BASALT_NVFP4_WRITER == "f6"
    && psvc.environment.BASALT_PROMPT_QUANTUM == "4096"
    && svcPlain.environment.BASALT_PROMPT_QUANTUM == "4096"
    && lib.hasInfix "--alias inkling-2-mini" psvc.serviceConfig.ExecStart
    && psvc.environment.HOME == "/var/lib/inkling2-rtx"
    && failed prof == [ ];
  sw = evalWith { services.inkling2-rtx = { enable = true; modelPath = "/var/lib/vllm/models/inkling.basalt"; profile = "nvfp4f6-4x160k";
                                            promptAttention = "f16";
                                            switch = { enable = true; omnirouteUrl = "http://127.0.0.1:20128"; omnirouteKeyFile = "/run/secrets/omniroute-mgmt";
                                                       qwenConnections = [ "q1" ]; inklingConnections = [ "i1" ]; }; }; };
  inHome = evalWith { services.inkling2-rtx = { enable = true; modelPath = "/home/celes/inkling-models/x.basalt"; }; };
  halfSwitch = evalWith { services.inkling2-rtx = { enable = true; modelPath = "/var/lib/vllm/models/x.basalt"; switch = { enable = true; omnirouteUrl = "http://x"; }; }; };
  swOk =
    sw.config.systemd.services.inkling2-rtx.environment.BASALT_PROMPT_ATTN == "f16"
    && svcPlain.environment.BASALT_PROMPT_ATTN == "fp8"
    && failed sw == [ ]
    && lib.any (p: lib.hasPrefix "inkling2-engine-switch" (p.name or "")) sw.config.environment.systemPackages
    && !(lib.any (p: lib.hasPrefix "inkling2-engine-switch" (p.name or "")) on.config.environment.systemPackages)
    && sw.config.systemd.services.inkling2-rtx.serviceConfig ? ExecStartPost
    && lib.length (failed inHome) == 1          # a model under /home is unreadable with ProtectHome
    && lib.length (failed halfSwitch) == 1;     # a routing URL without its key file
  base = { enable = true; modelPath = "/var/lib/vllm/models/inkling.basalt"; };
  rf = evalWith { services.inkling2-rtx = base // { profile = "nvfp4f6-4x160k"; ratfire.enable = true; }; };
  rsvc = rf.config.systemd.services.inkling2-rtx;
  dkvBad = evalWith { services.inkling2-rtx = base // { profile = "nvfp4f6-4x200k-dkv"; ratfire.enable = true; }; };
  dkv = evalWith { services.inkling2-rtx = base // { profile = "nvfp4f6-4x200k-dkv";
                                                     ratfire = { enable = true; enginePackage = self.packages.${system}.basalt-ratfire-dkv; }; }; };
  dsvc = dkv.config.systemd.services.inkling2-rtx;
  six = evalWith { services.inkling2-rtx = base // { profile = "nvfp4f6-6x256k-af6";
                                                     ratfire = { enable = true; enginePackage = self.packages.${system}.basalt-ratfire-dkv; }; }; };
  six6 = six.config.systemd.services.inkling2-rtx;
  rfOk =
    lib.hasInfix "--engine-bin" rsvc.serviceConfig.ExecStart
    && lib.hasInfix "basalt-inkling2-ratfire-spec" rsvc.serviceConfig.ExecStart
    && lib.hasInfix "--prompt-cache 24 --checkpoint-pool-mib 8192" rsvc.serviceConfig.ExecStart
    && rsvc.environment.BASALT_XT_U == "3" && rsvc.environment.BASALT_BATCH_SPEC_MAX == "7"
    && rsvc.environment.BASALT_CKPT_MSG_IDS == "200000,200001,200002,200003"
    && !(lib.hasInfix "--engine-bin" svcPlain.serviceConfig.ExecStart)
    && failed rf == [ ]
    && lib.length (failed dkvBad) == 1          # a -dkv profile on an engine without patch 0042
    && failed dkv == [ ]
    && lib.hasInfix "--max-context 204800" dsvc.serviceConfig.ExecStart
    && lib.hasInfix "basalt-inkling2-ratfire-dkv" dsvc.serviceConfig.ExecStart
    && dsvc.environment.BASALT_DSPARK_KV == "int8"
    && failed six == [ ]
    && lib.hasInfix "--parallel 6 --max-context 262144" six6.serviceConfig.ExecStart;
  svcPlain = on.config.systemd.services.inkling2-rtx;
  svc = on.config.systemd.services.inkling2-rtx;
  failed = cfg: lib.filter (a: !a.assertion) cfg.config.assertions;
  evalOk =
    !(off.config.systemd.services ? inkling2-rtx)
    && svc.wantedBy == [ ]
    && lib.hasInfix "127.0.0.1" svc.serviceConfig.ExecStart
    && lib.hasInfix "/run/arcane-gpu/5090.lock" svc.serviceConfig.ExecStart
    && svc.serviceConfig.IPAddressDeny == "any"
    && failed on == [ ]
    && profOk
    && swOk
    && rfOk
    && lib.length (failed bad) == 1; # host = 0.0.0.0 trips exactly the loopback assertion
in
pkgs.runCommand "inkling2-module-eval" { } ''
  ${if evalOk then "echo ok" else "echo module eval assertions failed; exit 1"} > $out
''
