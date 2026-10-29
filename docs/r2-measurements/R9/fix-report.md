# R9: composite equality of relative references

Branch: `fix/goose-r2-r9`.
Original baseline: `3ef85aa33971632971c80665f4b3dca7d4131dbc`.
Original product correction: `88482fc2c974820178d026fd0508fe339da3de52`.
Final cache-origin correction: `a13c57c5c5efaef6ebebe0f944c069ededd35d3c`.
Status: READY TO MEASURE. Full suite complete; four lock setup failures match the original baseline.

Only R9 is in scope. The final source remains based on the original baseline.
Master was `67ad0726167292029f3dce9c28e370db48e625cc` when correctness work
resumed on 2026-10-28. No rebase or change from that newer master was made.
Every baseline comparison below uses the unmodified original baseline.

## Inputs and required behavior

The full manifest and retained R9 report/evidence were read with `git show`:

```sh
git show aeef7d0f:docs/goose-r2-verification-wave.md
git show 357925983d9a577b6861783a197686e58d849ee7:docs/r2-verification/R9.md
git show 35792598:docs/r2-verification/evidence/R9/checker/O0.json
git show 35792598:docs/r2-verification/evidence/R9/checker/O2.json
git show 35792598:docs/r2-verification/evidence/R9/verification-summary.json
git show 35792598:test/r2_verification/R9/same_target.goose
git show 35792598:test/r2_verification/R9/different_target.goose
```

The equality rule in `docs/goose_spec.md`, section 4.5, requires reference
members to compare target identity. Valid baseline programs exit 0 but
report equal records with a common target as unequal, and equal-valued
records with different targets as equal. Direct identity, null, self and
scalar controls distinguish this error from rejected or invalid input.

## Change and owning layer

`src/codegen_types.h` owns structural equality. It now excludes relative
references from bytewise equality in fixed and variable layouts. A leaf
helper reads both offsets once. Self-relative fields decode from their
own original addresses. Optional zero offsets mean null; non-optional zero
offsets still identify the field address. Pool references with a common
origin compare offsets directly, since the origin cancels. Byte walkers
use this helper and advance each cursor by its own encoded width.
Reference leaves count as one scalar for equality planning.

`src/codegen_nodes.h` also needs a narrow equality-only correction. Copying
self-relative field offsets before a right operand with statements changes
their meaning. Equality now retains the original left storage address.
A spliced reference return is received with its declared reference type on
either side. This avoids a copied pointee after inlining. The call cases
failed on the earlier leaf-only correction at O0/O2, and at O2 after the
first operand correction; `caller-before-runs.json`, `focused-final-runs.json`
and `caller-O2-c.*` retain that proof. Other operators keep their current path.

Final validation found an additional R9 cache case: C layout mangles omit
origins in array elements and generic type arguments. A leaf-only origin
suffix let enclosing arrays and generic records/enums share the wrong
helper. The final equality key appends origins through array elements and
nominal generic arguments, including variant ADT arguments. It stops at
reference leaves and does not walk recursive nominal fields or targets.
Nominal identity already identifies declared fields. Shared C type names
and unrelated code generators remain unchanged. No runtime work is added
by the cache-key correction.

## Failing-first regression proof

The normal fixtures have exact expected output in `test/expected/`:

| Fixture | Covered behavior |
| --- | --- |
| `relative_composite_equality` | Same/different targets with equal payloads, `==`/`!=`, backward/forward offsets, nested records, fixed/limited arrays, slices and grow-only ranges, nulls, self, unequal length/scalar controls, left/right calls and inlined reference returns. |
| `relative_bytes_equality` | Varint self-relative records, variable-element ranges, fixed fields after variable fields, fixed-width and varint references in variable-mode ADTs, direct variant payload equality, tag/null/scalar controls. |
| `relative_equality_controls` | Non-optional zero offsets, u8/u64 self-relative offsets, u8/u16/u32/u64 and varint pool references, null pool fields, limited arrays and fixed-mode ADTs. |
| `relative_equality_cache` | Same translation unit with pool/self helpers in both emission orders, nested/fixed/limited arrays, generic records, two generic arguments with origins in both orders, variable arrays, varint generic records/enums and direct generic variants. Direct target, self, null and scalar controls are included. |

The final first three fixtures ran at O0/O2 on the original baseline:
all 6 programs exit 0, all 6 output checks fail for R9, checker status 1.
Direct identity controls pass. For example, baseline records print
`records false true true false`; required output is
`records true false false true`. Non-optional zero offsets print
`zero records true false true`; required is `zero records false true true`.
See `retry-master-final*`. These are the exact final call-expression fixtures.

The final cache fixture also ran at O0/O2 on the original baseline and on
the prior R9 compiler. Each pair has 2 program exits 0, 2 output mismatches
and checker status 1. Direct identity controls pass. On the prior R9
compiler, pool composites print `false false` where `true false` is required;
a self-relative array emitted after a pool helper prints `false true`.
See `cache-baseline-regression*` and `cache-checkpoint-regression*`.
The final cache fixture was valid and reachable before the correction was built.

The first R9 focused proof passed 24/24 on the final pre-cache compiler,
including O0/O2 call cases. Its source, tests, executable and CMake hashes
were checked before reuse in this continuation. See `focused-complete*`,
`provenance-complete-before.json`, `resumed-provenance-before.json` and
`resumed-focused-reuse.json`. The final cache compiler has a fresh 28/28 focused pass: the original 24,
the new cache case at O0/O2, and the existing `mangle_collisions` control at
O0/O2. See `focused-cache-final*`. The old 24/24 is not substituted for this run.

The focused checker accepts an explicit compiler and saves every command,
child stdout/stderr/status, expected output and match result. Commands:

```sh
GOOSE_HOME="$PWD/build/goose-home" \
python3 docs/r2-fixes/evidence/R9/run_logged.py retry-master-final \
  mise exec clang@23.1.3 -- \
  python3 docs/r2-fixes/evidence/R9/check_focused.py \
  retry-master-final-runs --exe \
  /home/dev/.t3/worktrees/goose/t3-cd2fa659/build-r2-verify/goose \
  relative_composite_equality relative_bytes_equality relative_equality_controls
GOOSE_HOME="$PWD/build/goose-home" \
python3 docs/r2-fixes/evidence/R9/run_logged.py cache-baseline-regression \
  mise exec clang@23.1.3 -- \
  python3 docs/r2-fixes/evidence/R9/check_focused.py \
  cache-baseline-regression-runs --exe \
  /home/dev/.t3/worktrees/goose/t3-cd2fa659/build-r2-verify/goose \
  relative_equality_cache
```

## Builds and frozen provenance

The original worker used one normal `build` directory with `-j1` and no
debug symbols. The retry first reused its frozen compiler read-only from
`/home/dev/.t3/worktrees/goose/t3-fe2cc6d5/build/goose`, without an executable
copy or redundant build. Its SHA-256 is
`a6bd0ce4e23dd7a4df961ac297585b7707d2da5a592a004e6e0b6f725c149eb0`.
`compile-inline-corrected.*` records the normal build, status 0 and empty
stderr, from product commit `88482fc2`. Source/tests/cache/binary hashes
matched before the first resumed full suite.

The original baseline compiler was retained at
`/home/dev/.t3/worktrees/goose/t3-cd2fa659/build-r2-verify/goose`, SHA-256
`934401a7de32bbf35434722c1f12836f8baba747dacb5eb524be03bc9305a58d`.
It matches retained verification provenance. The Debug configuration,
`-O0 -g0` C/C++ flags, GCC 14.2.0 compilers and empty builtin-library list
match the R9 normal build. Its product source matches the original baseline,
not current master. See `retry-master-provenance.json` and the explicit
original-commit source check in `resumed-focused-reuse.json`.

The cache correction needs a new compiler. The existing retry `build`
directory is reused. No extra build directory or executable copy is made.
Before large work, free disk space was checked: about 30 GB before the
first suite and about 29 GB before the cache build. No other worker's files
or retained executable were removed. Process-scoped Clang resolves to
`/home/dev/.local/share/mise/installs/clang/23.1.3/.mise-bins/clang`;
native C resolves to GCC 14.2.0. No global tool setting changed.

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 \
python3 docs/r2-fixes/evidence/R9/run_logged.py configure-cache \
  mise exec clang@23.1.3 -- cmake -S . -B build -G Ninja \
  -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS= \
  -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_C_FLAGS_DEBUG='-O0 -g0'
CMAKE_BUILD_PARALLEL_LEVEL=1 \
python3 docs/r2-fixes/evidence/R9/run_logged.py build-cache \
  mise exec clang@23.1.3 -- cmake --build build -j1
```

## Full-suite results and setup checks

The interrupted old-worktree suite was terminated for the global comparison
hold. Its partial streams contain only the profile line and empty stderr.
The wrapper's wait status was lost before its JSON was written. No full
validation is claimed from it. Exact process/signal records remain in
`comparison-hold-processes.json` and `comparison-hold-validation.json`.
The hold was explicitly lifted on 2026-10-28. No old suite remained active.

The first resumed normal suite used the frozen pre-cache compiler:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 \
python3 docs/r2-fixes/evidence/R9/run_logged.py full-resumed \
  mise exec clang@23.1.3 -- python3 -u test/run_tests.py \
  --exe /home/dev/.t3/worktrees/goose/t3-fe2cc6d5/build/goose \
  --profile baseline --cc native --require-clang -j1
```

It completed with 5033 checks passed, 5 failed, status 1. Outer stderr was
empty. All five failures reported an unavailable or occupied shared-native
lock. Exact names: `benchmark declarations`, `benchmark runtime`,
`benchmark checksums`, `benchmark thermal`, `benchmark compatibility`.
Child tracebacks and diagnostics are retained in `full-resumed.stdout`.
See `full-resumed-summary.json` for section counts. No lock was bypassed.

The same five functional scripts ran against the unmodified original
baseline with the same Clang environment and one build job. The first two
failed with lock contention, status 1. The other three passed after the lock
became available: checksums reported 6 cases; thermal reported 11 scripted
scenarios, 5 failure-evidence scenarios and monitor checks; compatibility
reported 17 checks. See `baseline-named-failures.json` and
`baseline-bench_*.{json,stdout,stderr}`. Changing lock state is a setup issue.
These results are not described as five proven pre-existing product defects.

Historical setup mistakes are preserved and are not regression proof:
initial cross-root/indexed-variable-size fixture drafts; a C++ name error
before the corrected build; list/text and key-name errors in a provenance
helper; a fixed array of varint elements; an accidental `BytesBytesGroup`
name. The final normal fixtures are valid. Captures retain stderr and status.
`cache-origin-final-before.*` and `cache-origin-valid-before.*` are the two
rejected cache-fixture drafts, not product failures.

## Cost analysis and measurement handoff

No separate performance workload, timing command or measurement lease was
used. Normal suite functional scripts that test benchmark-driver behavior
are authorized correctness checks; their output is not performance evidence.
These costs follow from source; no speed, memory or code-size gain is claimed.

| Touched path or shared caller | Cost |
| --- | --- |
| `BitwiseEq` and its fixed-layout callers (`EqX`, limited arrays, byte walks) | One type-kind branch at reference leaves during code generation. Layouts with relative fields now compare semantic fields rather than raw bytes. Scalar-only layouts keep their existing generated paths. |
| Binary equality operand capture (`src/codegen_nodes.h`) | For fixed equality, inspect whether the type holds self-relative fields. Such operands retain one pointer to original storage instead of copying the record. No new runtime heap allocation; right operand evaluation follows left address evaluation. The compiler walks by-value type fields and generates pointer-local strings per affected expression. An inlined reference return receives one pointer local instead of a copied pointee on either side. Other operators retain their current path. |
| `EqScalars` | A relative reference now counts as one leaf. No runtime work. The bytewise eligibility check rejects these layouts before the count in `EqX`. |
| `EqFn` generation | One cached helper per reference storage/pointee/optional/origin form as needed, plus the composite helper already used by structural comparison. The key visits array nesting and generic-argument metadata per lookup. Its origin tags can grow the compiler string. New strings and cache entries are compiler-side costs per distinct emitted layout/origin form. No per-runtime-element allocation. |
| Fixed self-relative leaf | Two offset loads, two address additions, and one address equality. Optional leaves add two null selections. Two scalar local variables; no value copy, allocation, recursion through targets, or data-dependent scan of pointees. |
| Pool-relative leaf | Two offset loads and one integer equality. The common origin need not be loaded or added. Fixed pool layouts lose their former whole-layout `memcmp` option under the required exclusion. |
| Nested structs, variants, fixed ADTs, fixed arrays, limited arrays | Existing field/tag/length/element traversal, with the corrected leaf helper. Affected fixed layouts can have more code and calls than the former raw byte comparison. Early mismatch returns remain. No new element buffers. |
| Slices and grow-only array ranges (`GenRangeEq`) | Existing length check and element loop. Each affected element uses semantic equality at its existing location. No range copy or new allocation. |
| Variable records, arrays, and ADTs (`EmitEqBytes`, `EmitEqWalk`) | Relative fields force a structural walk instead of whole-value `memcmp`. A varint reference decodes each offset once for identity and scans each encoding once more to advance its cursor. This follows the existing read/size helper interfaces. Extra work is proportional to visited encoded fields; no new runtime buffers. |
| Scalar, bool, float, plain reference and slice-identity controls | Their generated leaf comparisons are unchanged. Whole-value equality paths without relative fields keep their current eligibility. |


The cache-key visitor adds compiler work proportional to array nesting and
generic-argument metadata per lookup. It does not recursively scan nominal
fields or pointees. It can grow a compiler string and create additional
cached helpers per distinct origin form. Runtime structural walks scale
with visited fields/elements and encoded widths, because offset bytes are
insufficient for target identity. Early mismatches still return early.
No new runtime heap allocation or element buffer is introduced.

Proposed future measurement workloads, for the coordinator only:

1. Fixed records with one/several relative links and u16/u32/u64 widths;
   same/different targets, nulls, early/late scalar mismatches.
2. Nested records, fixed/limited arrays, slices and grow-only ranges with
   short/long equal runs and early/late mismatches.
3. Varint records, arrays and ADTs, short/multi-byte encodings and fixed
   fields after variable fields.
4. Pool-only and mixed pool/self generic composites, including cache forms
   in both orders, to check runtime, compiler work and generated code size.
5. Scalar-struct, byte-run, float and bytes-value controls. Include many
   distinct generic equality types to assess key/cache compiler costs.

A wrong baseline equality result is not equivalent runtime work. A clear
measured loss parks the fix. Measurement is a future handoff; no lease use,
transfer, PR, push, landing, upstream filing, GPU work, extra checkout,
agent or Claude process is part of this continuation.

## Final compiler and focused checkpoint

The normal cache build exited 0 with empty stderr; see `build-cache.*`.
The final compiler SHA-256 is
`079169bd58d024706df9ff5d85817766de928017a4102cdc868bae02aff39626`.
Its generated version is `v2026.3-452-ga13c57c5`. Product source and final
fixtures match `a13c57c5c5efaef6ebebe0f944c069ededd35d3c`.
`provenance-cache-before.json` retains every focused fixture/expected-output
hash, compiler/cache hashes, normal build configuration and version header.

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 GOOSE_HOME="$PWD/build/goose-home" \
python3 docs/r2-fixes/evidence/R9/run_logged.py focused-cache-final \
  mise exec clang@23.1.3 -- \
  python3 docs/r2-fixes/evidence/R9/check_focused.py focused-cache-final-runs \
  relative_composite_equality relative_bytes_equality relative_equality_controls \
  scalar_struct_equality float_equality bytes_value_equality byte_run_equality \
  self_relative_adt_payloads relative_operands relative_copy_forms \
  relative_default_values relative_elements relative_equality_cache mangle_collisions
CMAKE_BUILD_PARALLEL_LEVEL=1 \
python3 docs/r2-fixes/evidence/R9/run_logged.py full-cache-final \
  mise exec clang@23.1.3 -- python3 -u test/run_tests.py \
  --exe build/goose --profile baseline --cc native --require-clang -j1
```

The focused checker exits 0; all 28 child programs exit 0 with exact stdout.
Outer stderr is empty. Child progress output is retained in the run JSON.
The full suite completed normally. Its exact result and original-baseline
comparison are recorded below; no full-suite pass is claimed.

## Final validation and handoff

The final normal suite completed with status 1: **5040 checks passed and
4 checks failed**, 5044 total. All four failures are shared-native lock
setup failures. Exact names and focused comparisons:

| Full-suite failure | Same functional script | Original baseline | Final compiler |
| --- | --- | --- | --- |
| `benchmark runtime` | `test/bench_runtime.py` | status 1, lock diagnostic | status 1, lock diagnostic |
| `benchmark checksums` | `test/bench_checksums.py` | status 1, lock diagnostic | status 1, lock diagnostic |
| `benchmark thermal` | `test/bench_thermal.py` | status 1, lock diagnostic | status 1, lock diagnostic |
| `benchmark compatibility` | `test/bench_compatibility.py` | status 1, lock diagnostic | status 1, lock diagnostic |

Each diagnostic contains
`shared-native benchmark lock unavailable or occupied`. The paired checks
ran one at a time, against unmodified original baseline
`3ef85aa33971632971c80665f4b3dca7d4131dbc` and the final compiler, with
process-scoped Clang 23.1.3 and `CMAKE_BUILD_PARALLEL_LEVEL=1`.
`final-named-failure-checks.json` records all 8 commands/statuses.
`final-{baseline,fixed}-bench_*.{json,stdout,stderr}` retains the complete
per-script evidence. The functional scripts, thermal source fixture and
driver sources match the original baseline; see
`baseline-functional-source-check.json`. No lock was bypassed, and these
setup failures are not called product defects. No unrelated fix was made.

The full run's own stderr is empty. Its stdout includes child tracebacks,
section counts and the completed summary; see `full-cache-final.*` and
`full-cache-final-summary.json`. The run passed 1306 front-end checks,
621 generated-C checks at O0/O2, 146 debug checks, 713 JIT checks,
1873 typecheck rejection checks, all 23 bootstrap checks, all 52 sample
checks, and the other sections listed in the summary. Expected skips are
recorded in stdout: native layers were not built in, some JIT operations
are unsupported, huge pages are unavailable and commit-limit tests require
Windows. No GPU work was run. Full-suite execution is complete, not deferred.
The four lock-blocked functional checks remain an explicit setup limit.

The final focused result is **28/28**, checker status 0, including all
original 24 cases. All 8 original-baseline regression programs exit 0 and
fail exact-output checks for the assigned bug: original 6 plus cache 2.
Both checkers exit 1 as intended. The prior R9 compiler also fails the new
cache regression at both levels with program exits 0. All direct identity
controls pass. Final equality behavior is covered through native O0/O2,
TinyCC and debug paths in the normal suite, in addition to focused runs.

The exact remaining functional checks were invoked with this command form,
for the four scripts in the table and each retained compiler path:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 \
python3 docs/r2-fixes/evidence/R9/run_logged.py final-<kind>-<script> \
  mise exec clang@23.1.3 -- python3 test/<script>.py <compiler-path>
```

`provenance-cache-after.json` verifies that all saved source, test, runner,
expected-output, CMake-cache and executable hashes still match the frozen
pre-suite records. Product source matches `a13c57c5` with no test/source
diff. The executable's version/header and SHA-256 match the normal build.
The report does not infer binary identity from a newer documentation commit.
No owned heavy PID or queued heavy command remains.

**READY TO MEASURE** is a future handoff with the four baseline-equivalent
setup failures disclosed above. R9 changes performance-sensitive generated
equality and compiler cache-key paths. The cost table and proposed workloads
state their costs and coverage. No runtime heap allocation is added;
compiler key/output strings and distinct cached helpers can allocate.
No performance gain, memory gain or code-size gain is claimed. The
coordinator must measure before landing and park a clear loss. No
measurement command, lease request/transfer, push, PR or landing is queued.
