# kivi block: patches 0012 .. 0022 on patches/0001..0006, 0010, 0011 (--kv kivi5: per-channel 5-bit keys in sealed 128-token groups, NVFP4 values).
# patchPick ignores names that have no file yet, so the attrs grow as the patches land. Not run on a GPU.
{ lib, mk, patchPick }:
let
  base = [ "0001" "0002" "0003" "0004" "0005" "0006" "0010" "0011" ];
  kivi = patchPick (base ++ [ "0012" "0013" "0014" "0015" "0016" "0017" "0018" "0019" "0020" "0021" "0022" "0023" "0024" "0025" "0026" ]);
in
{
  basalt-kivi = mk { patches = kivi; pname = "basalt-inkling2-kivi"; };
  basalt-kivi-tests = mk { patches = kivi; withTests = true; pname = "basalt-inkling2-kivi-tests"; };
}
