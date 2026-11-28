# decode-fuse block: patches/0001..0006 plus patches-fuse/ (BASALT_INK_FUSE decode combine v2). Not run on a GPU.
{ lib, mk, patchSet, patchesDir }:
let
  fuseSeries = lib.sort (a: b: a < b) (map (n: patchesDir + "/${n}")
    (lib.filter (n: lib.hasSuffix ".patch" n) (builtins.attrNames (builtins.readDir patchesDir))));
in
{
  basalt-fuse = mk { patches = patchSet "0006" ++ fuseSeries; pname = "basalt-inkling2-fuse"; };
  basalt-fuse-tests = mk { patches = patchSet "0006" ++ fuseSeries; withTests = true; pname = "basalt-inkling2-fuse-tests"; };
}
