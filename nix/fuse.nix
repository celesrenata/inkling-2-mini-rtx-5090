# decode-fuse block: patches/0001..0006 plus patches-fuse/ (BASALT_INK_FUSE, a bit mask: 1 combine v2 (0201), 2 controller chain
# fusion (0202), 4 ring-window combine in the attention kernel's tail (0203)). Not run on a GPU. basalt-fuse and basalt-fuse-tests
# build the whole series; basalt-fuse-0201, -0202, -0203 (and -tests) build the series up to and including that patch, so each
# patch builds on its own.
{ lib, mk, patchSet, patchesDir }:
let
  fuseSeries = lib.sort (a: b: a < b) (map (n: patchesDir + "/${n}")
    (lib.filter (n: lib.hasSuffix ".patch" n) (builtins.attrNames (builtins.readDir patchesDir))));
  # the fuse patches whose 4-digit prefix is <= last
  fusePick = last: lib.filter (p: builtins.substring 0 4 (baseNameOf p) <= last) fuseSeries;
  upTo = last: patchSet "0006" ++ fusePick last;
in
{
  basalt-fuse = mk { patches = patchSet "0006" ++ fuseSeries; pname = "basalt-inkling2-fuse"; };
  basalt-fuse-tests = mk { patches = patchSet "0006" ++ fuseSeries; withTests = true; pname = "basalt-inkling2-fuse-tests"; };
  basalt-fuse-0201 = mk { patches = upTo "0201"; pname = "basalt-inkling2-fuse-0201"; };
  basalt-fuse-0201-tests = mk { patches = upTo "0201"; withTests = true; pname = "basalt-inkling2-fuse-0201-tests"; };
  basalt-fuse-0202 = mk { patches = upTo "0202"; pname = "basalt-inkling2-fuse-0202"; };
  basalt-fuse-0202-tests = mk { patches = upTo "0202"; withTests = true; pname = "basalt-inkling2-fuse-0202-tests"; };
  basalt-fuse-0203 = mk { patches = upTo "0203"; pname = "basalt-inkling2-fuse-0203"; };
  basalt-fuse-0203-tests = mk { patches = upTo "0203"; withTests = true; pname = "basalt-inkling2-fuse-0203-tests"; };
}
