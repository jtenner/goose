### R9: Composite equality compares relative offsets instead of target identity

Severity: medium. Source: `src/codegen_types.h:1262`, `:1273`, and `:1307`.

Reference members of a composite compare by target identity (`docs/goose_spec.md:1307`). A self-relative reference's stored offset depends on the field address. `BitwiseEq` treats such a reference as bytewise-comparable; `EqScalars` forces the containing struct onto the `memcmp` path. The target addresses are never decoded.

Reproduce: `python3 test/bug_hunt_r2/codegen_values/check_relative_equality.py --goose build-hunt-r2/goose`. The fixture creates valid nodes in a grow-only array. At both `-O0` and `-O2`, equal records pointing to the same target compare false, and otherwise equal records pointing to different targets compare true. Both programs exit 0; the checker exits 1. Direct reference identity, null, and self-comparison controls pass. Full source and evidence: `test/bug_hunt_r2/codegen_values/FINDINGS.md`.

Fix brief: compare decoded target addresses, including null handling, and exclude these fields from bytewise equality. Preserve each field's original address through nested layouts; a copied comparison temporary is the wrong origin. Disabling `memcmp` alone is insufficient. Shared callers include structs, variants, arrays, and variable-layout comparisons.
