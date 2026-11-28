# k8v4 block: patch 0012 (prompt-path key store takes the NVFP4 writer) and 0013..0015 (--kv k8v4), all on patches/0001..0006, 0010, 0011.
# patchPick ignores names that have no file yet. Not run on a GPU.
{ lib, mk, patchPick }:
let
  base = [ "0001" "0002" "0003" "0004" "0005" "0006" "0010" "0011" ];
  writerfix = patchPick (base ++ [ "0012" ]);
  k8v4 = patchPick (base ++ [ "0012" "0013" "0014" "0015" ]);
in
{
  basalt-nvfp4kv-writerfix = mk { patches = writerfix; pname = "basalt-inkling2-nvfp4kv-writerfix"; };
  basalt-nvfp4kv-writerfix-tests = mk { patches = writerfix; withTests = true; pname = "basalt-inkling2-nvfp4kv-writerfix-tests"; };
  basalt-k8v4 = mk { patches = k8v4; pname = "basalt-inkling2-k8v4"; };
  basalt-k8v4-tests = mk { patches = k8v4; withTests = true; pname = "basalt-inkling2-k8v4-tests"; };
}
