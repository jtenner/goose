# Value code review

Baseline: `47d155734b750965448ed61ad0e347e0b963324e`.
Product code was not changed. No timing tests, benchmarks, or full suites ran.

## Confirmed: relative-reference members compare stored offsets, not target identity

Severity: medium. Primary location: `src/codegen_types.h:1262`.
Related locations: `src/codegen_types.h:1273` and `src/codegen_types.h:1307`.

The specification at `docs/goose_spec.md:1307` says that reference members of
compared composites compare by identity. The self-relative offset of a reference
depends on the address of its own field. Two fields with the same target can have
different stored offsets. Conversely, equal stored offsets in two records can
point to different targets.

`BitwiseEq` treats a fixed-width relative reference as bitwise-comparable through
its default return at line 1262. The containing struct inherits that result.
`EqScalars` deliberately counts a relative-reference leaf as the cap (line 1273
and the default at lines 1288–1290). `EqX` thus compares the complete struct with
`memcmp` at lines 1307–1308. No target address is decoded.

The focused fixture `relative_reference_equality.goose` has a 12-byte `Node`
containing an 8-byte integer and a 4-byte optional self-relative reference.
Nodes 1 and 2 both have value 2 and both refer to node 0. Their stored offsets are
-20 and -32, so the struct comparison returns false. Nodes 1 and 3 have value 2
but refer to different nodes (0 and 2); both offsets are -20, so their comparison
returns true. Direct `.==` checks decode the references and return the correct
identity results in both cases.

Run from the repository root:

```sh
python3 test/bug_hunt_r2/codegen_values/check_relative_equality.py \
  --goose build-hunt-r2/goose \
  --evidence-dir /tmp/goose-r2-codegen_values/evidence
```

Both `-O0` and `-O2` finish with process exit 0 and the following output:

```text
same_target true
same_records false
different_target false
different_records true
same_null true
self true
```

Expected: `same_records true` and `different_records false`; the other four
lines are passing controls. The checker exits 1 while this defect is present.
It first requires the fixture to pass the type checker. It checks the full
output, not merely process failure.

The compiler is the root-built `build-hunt-r2/goose`. Its SHA-256 is
`89782b6b17b5e8229b6daf2211ad7a6d9365541a3a3ed3bc22a84a289eca07cc`.
Raw commands, stdout, stderr, exit status, and compiler identity are in the
evidence directory. Generated C is in
`/tmp/goose-r2-codegen_values/relative_reference_equality.c`; its struct equality
expressions use 12-byte `memcmp` calls. The Python checker passed a syntax check.

A fix must exclude self-relative references from bytewise equality and compare
their decoded target addresses, with offset 0 treated as null for optional
fields. It must preserve each field's original address through nested fixed
and variable layouts: merely decoding from a copied comparison temporary would
use the wrong origin. Add the two target/offset cases above as regressions.
Shared equality callers include structs, variants, arrays, and variable-layout
walks. This review makes no performance claim and makes no implementation change.

## Scope and cleared paths

Read the prior F1–F11 report first. Those fix areas were excluded.

Reviewed value locations and loading, reference decay, fixed and limited array
adaptation, construction routing, call result and ADT adaptation, frame-object
copy/construction, field and array literal construction, fill capture, fixed
layout/type naming, default construction, and structural equality. Selected
scalar and conditional code was read only to follow those paths.

Cleared focused candidates:

- A slice of variable-size elements as a struct member still compares its
  pointer and length through a 16-byte comparison; this respects the member
  identity rule.
- Named initializers with observable effects in reversed declaration order
  are rejected by the checker under the explicit rule in section 4.2.
- A zero-length array cannot be a struct field; the checker rejects it under
  section 3.4.
- A direct copy of a resizable enum is rejected by the checker as an explicit
  backend limit. This is not counted as a new finding.

Limitations: no exhaustive aggregate matrix, platform variants, or full suites.
The untrusted-byte verifier was not audited, and no vulnerability reproduction
was developed. The reviewed code includes additional paths for which there is
no focused execution evidence. Only the one finding above is confirmed.
