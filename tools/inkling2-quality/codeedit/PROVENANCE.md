# codeedit provenance

Functions are copied unchanged from the vendored MIT corpus (`../corpus`; `../corpus/MANIFEST.json` has repo, rev
and sha256 per file, `tasks.json` has each function's line and sha256). Each was chosen because it uses only
builtins and its own arguments (no module globals, no imports), so it runs stand-alone as `target.py`.

The unittest files in `tests/` were authored for this harness (not taken from either project) and are MIT like the
repository. `selftest --only t5-7` checks that each passes on the original function. The builder only uses mutants
that make at least one test fail (checked when the case is built).

Mutators (AST, `iq/tests/codeedit.py`): comparison flip, off-by-one on an integer constant, wrong default value,
swapped operands.
