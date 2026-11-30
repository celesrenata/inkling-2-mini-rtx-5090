{
  description = "Project Inkling: Basalt (pinned) serving Inkling 2 Mini on one RTX 5090";
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    # Pinned upstream: jesdga95/basalt @ 6035661e (MIT). flake.lock records the narHash.
    basalt = {
      url = "github:jesdga95/basalt/6035661ec669231b1c94ff07544a9fe76282972c";
      flake = false;
    };
  };
  outputs = inputs@{ self, nixpkgs, basalt, ... }:
    let
      lib = nixpkgs.lib;
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
        config = { allowUnfree = true; nvidia.acceptLicense = true; };
      };
      cuda = pkgs.cudaPackages_13_3;
      mk = args: pkgs.callPackage ./nix/basalt.nix ({ inherit cuda; src = basalt; } // args);
      # PR #702 series (AD-1 option "pinned Basalt plus patches"); empty until patches/ holds the series
      series = lib.sort (a: b: a < b) (map (n: ./patches + "/${n}")
        (lib.filter (n: lib.hasSuffix ".patch" n) (builtins.attrNames (builtins.readDir ./patches))));
      # cumulative series prefix: patchSet "0003" is 0001..0003
      patchSet = last: lib.filter (p: builtins.substring 0 4 (baseNameOf p) <= last) series;
      # ultra-context block: patches-ultra/ (ISTA GSQ-RCO GGUF loading, PR #750 + #799) applies on top of patches/0001..0006
      ultraSeries = lib.sort (a: b: a < b) (map (n: ./patches-ultra + "/${n}")
        (lib.filter (n: lib.hasSuffix ".patch" n) (builtins.attrNames (builtins.readDir ./patches-ultra))));
      # expert-tune block: patches-expert/ (BASALT_XT_TUNE variants of the routed-expert decode kernels) applies on top of patches/0001..0006
      expertSeries = lib.sort (a: b: a < b) (map (n: ./patches-expert + "/${n}")
        (lib.filter (n: lib.hasSuffix ".patch" n) (builtins.attrNames (builtins.readDir ./patches-expert))));

      # an explicit subset by 4-digit prefix: patchPick ["0001" "0006" "0010"] is those patches only (0010 and 0011 apply on 0001..0006, not on 0007..0009)
      patchPick = names: lib.filter (p: lib.elem (builtins.substring 0 4 (baseNameOf p)) names) series;
      # prefill FP8 attention: patches-prefill/ (BASALT_PROMPT_ATTN=fp8) applies on top of patches/0001..0006
      prefillSeries = lib.sort (a: b: a < b) (map (n: ./patches-prefill + "/${n}")
        (lib.filter (n: lib.hasSuffix ".patch" n) (builtins.attrNames (builtins.readDir ./patches-prefill))));
      # iq-decode block: patches-iq/ (GPU decode for IQ/Q2_0 routed experts) applies on top of the ultra series
      iqSeries = lib.sort (a: b: a < b) (map (n: ./patches-iq + "/${n}")
        (lib.filter (n: lib.hasSuffix ".patch" n) (builtins.attrNames (builtins.readDir ./patches-iq))));
      basaltPkg = mk { };
      basaltTests = mk { withTests = true; pname = "basalt-inkling2-tests"; };
      wrappers = pkgs.callPackage ./nix/wrappers.nix { basalt = basaltPkg; inherit basaltTests; };
      inkling2 = pkgs.symlinkJoin { name = "inkling2"; paths = [ wrappers basaltPkg ]; };
      # the frozen canary candidate (nix/kivi.nix): the whole patch series plus FP8 prompt attention, with its own wrappers
      kiviSet = import ./nix/kivi.nix { inherit lib mk patchPick; };
      wrappersCandidate = pkgs.callPackage ./nix/wrappers.nix { basalt = kiviSet.basalt-candidate; basaltTests = kiviSet.basalt-candidate-tests; };
      inkling2-candidate = pkgs.symlinkJoin { name = "inkling2-candidate"; paths = [ wrappersCandidate kiviSet.basalt-candidate ]; };
    in
    {
      # decode-fuse block (nix/fuse.nix): basalt-fuse, basalt-fuse-tests (whole series), basalt-fuse-0201, -0202, -0203 (+ -tests: the series up to that patch); BASALT_INK_FUSE mask 1, 2, 4
      packages.${system} = (import ./nix/k8v4.nix { inherit lib mk patchPick; }) // kiviSet // (import ./nix/fuse.nix { inherit lib mk patchSet; patchesDir = ./patches-fuse; }) // {
        default = inkling2;
        inherit inkling2 inkling2-candidate wrappers;
        basalt = basaltPkg;
        basalt-tests = basaltTests;
        basalt-nvfp4kv = mk { patches = patchSet "0002"; pname = "basalt-inkling2-nvfp4kv"; };
        basalt-nvfp4kv-tests = mk { patches = patchSet "0002"; withTests = true; pname = "basalt-inkling2-nvfp4kv-tests"; };
        # reader A: exact byte_perm E2M1 decode (patch 0003); BASALT_NVFP4_READER=legacy|a
        basalt-nvfp4kv-readerA = mk { patches = patchSet "0003"; pname = "basalt-inkling2-nvfp4kv-readerA"; };
        basalt-nvfp4kv-readerA-tests = mk { patches = patchSet "0003"; withTests = true; pname = "basalt-inkling2-nvfp4kv-readerA-tests"; };
        # reader B: cp.async staged raw ring (patch 0004, cumulative on A); BASALT_NVFP4_READER=legacy|a|b2|b3
        basalt-nvfp4kv-readerB = mk { patches = patchSet "0004"; pname = "basalt-inkling2-nvfp4kv-readerB"; };
        basalt-nvfp4kv-readerB-tests = mk { patches = patchSet "0004"; withTests = true; pname = "basalt-inkling2-nvfp4kv-readerB-tests"; };
        # reader C: NVFP4 KH=32 staged variant + launch rule (patch 0005, cumulative on A+B); BASALT_NVFP4_READER=legacy|a|b2|b3|c
        basalt-nvfp4kv-readerC = mk { patches = patchSet "0005"; pname = "basalt-inkling2-nvfp4kv-readerC"; };
        basalt-nvfp4kv-readerC-tests = mk { patches = patchSet "0005"; withTests = true; pname = "basalt-inkling2-nvfp4kv-readerC-tests"; };
        # reader D1: quad-softmax kernel in its own sm_120a unit (patch 0006, cumulative on A+B+C); BASALT_NVFP4_READER=legacy|a|b2|b3|c|d1
        basalt-nvfp4kv-readerD1 = mk { patches = patchSet "0006"; pname = "basalt-inkling2-nvfp4kv-readerD1"; };
        basalt-nvfp4kv-readerD1-tests = mk { patches = patchSet "0006"; withTests = true; pname = "basalt-inkling2-nvfp4kv-readerD1-tests"; };
        # reader D2: D1 with the hardware E2M1 decode cvt.rn.f16x2.e2m1x2 (patch 0007); BASALT_NVFP4_READER=legacy|a|b2|b3|c|d1|d2
        basalt-nvfp4kv-readerD2 = mk { patches = patchSet "0007"; pname = "basalt-inkling2-nvfp4kv-readerD2"; };
        basalt-nvfp4kv-readerD2-tests = mk { patches = patchSet "0007"; withTests = true; pname = "basalt-inkling2-nvfp4kv-readerD2-tests"; };
        # reader D3: residency rewrite, K decoded into mma fragments, per-warp V panels, 4 blocks per SM where registers allow (patch 0008, default); BASALT_NVFP4_READER=legacy|a|b2|b3|c|d1|d2|d3
        basalt-nvfp4kv-readerD3 = mk { patches = patchSet "0008"; pname = "basalt-inkling2-nvfp4kv-readerD3"; };
        basalt-nvfp4kv-readerD3-tests = mk { patches = patchSet "0008"; withTests = true; pname = "basalt-inkling2-nvfp4kv-readerD3-tests"; };

        # reader X1 (EXPERIMENTAL): d3 with Q quantised to NVFP4 and QK on mma.kind::mxf4nvf4; changes numerics, never the default (patch 0009; d3 stays the default); select with BASALT_NVFP4_READER=x1
        basalt-nvfp4kv-readerX1 = mk { patches = patchSet "0009"; pname = "basalt-inkling2-nvfp4kv-readerX1"; };
        basalt-nvfp4kv-readerX1-tests = mk { patches = patchSet "0009"; withTests = true; pname = "basalt-inkling2-nvfp4kv-readerX1-tests"; };

        # ultra-context block: 0001..0006 plus patches-ultra/ (no GPU run yet)
        basalt-ultra = mk { patches = patchSet "0006" ++ ultraSeries; pname = "basalt-inkling2-ultra"; };
        basalt-ultra-tests = mk { patches = patchSet "0006" ++ ultraSeries; withTests = true; pname = "basalt-inkling2-ultra-tests"; };
        # expert-tune block: 0001..0006 plus patches-expert/ (no GPU run yet; BASALT_XT_TUNE unset runs the original kernels)
        basalt-expert = mk { patches = patchSet "0006" ++ expertSeries; pname = "basalt-inkling2-expert"; };
        basalt-expert-tests = mk { patches = patchSet "0006" ++ expertSeries; withTests = true; pname = "basalt-inkling2-expert-tests"; };

        # patch 0010 on 0001..0006 (reader d1 stays the default): BASALT_KV_DUMP=<dir> dumps pre-quantisation K, V and sampled Q of a prefill; BASALT_KV_DUMP_Q=from=<p>,every=<n>
        basalt-nvfp4kv-kvdump = mk { patches = patchPick [ "0001" "0002" "0003" "0004" "0005" "0006" "0010" ]; pname = "basalt-inkling2-nvfp4kv-kvdump"; };
        basalt-nvfp4kv-kvdump-tests = mk { patches = patchPick [ "0001" "0002" "0003" "0004" "0005" "0006" "0010" ]; withTests = true; pname = "basalt-inkling2-nvfp4kv-kvdump-tests"; };
        # patches 0010 and 0011 on 0001..0006: BASALT_NVFP4_WRITER=legacy|f6|mse[+r128|+r16|+r0] (unset = the shipped writer) and the kv dump
        basalt-nvfp4kv-writer = mk { patches = patchPick [ "0001" "0002" "0003" "0004" "0005" "0006" "0010" "0011" ]; pname = "basalt-inkling2-nvfp4kv-writer"; };
        basalt-nvfp4kv-writer-tests = mk { patches = patchPick [ "0001" "0002" "0003" "0004" "0005" "0006" "0010" "0011" ]; withTests = true; pname = "basalt-inkling2-nvfp4kv-writer-tests"; };
        # prefill FP8 attention: 0001..0006 plus patches-prefill/ (BASALT_PROMPT_ATTN=fp8; no GPU run yet)
        basalt-prefill = mk { patches = patchSet "0006" ++ prefillSeries; pname = "basalt-inkling2-prefill"; };
        basalt-prefill-tests = mk { patches = patchSet "0006" ++ prefillSeries; withTests = true; pname = "basalt-inkling2-prefill-tests"; };
        # iq-decode block: ultra series plus patches-iq/ (no GPU run yet)
        basalt-iq = mk { patches = patchSet "0006" ++ ultraSeries ++ iqSeries; pname = "basalt-inkling2-iq"; };
        basalt-iq-tests = mk { patches = patchSet "0006" ++ ultraSeries ++ iqSeries; withTests = true; pname = "basalt-inkling2-iq-tests"; };
      };
      nixosModules = rec {
        default = import ./nix/module.nix { inherit self; };
        inkling2-rtx = default;
      };
      checks.${system} = {
        # builds BUILD_TESTING=ON and runs only `ctest -L cpu` inside the sandbox (no GPU device)
        basalt-cpu-tests = basaltTests;
        module-eval = import ./nix/checks.nix { inherit self nixpkgs pkgs system; };
      };
    };
}
