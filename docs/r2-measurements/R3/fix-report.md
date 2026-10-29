# R3: infer references for untyped block parameters

The fix adds `RefArg(c->args[i], argvals[i])` before `NaturalType` in the
untyped-parameter branch of `TypeCheck::CheckFunValCall`. A referenceable,
non-fixed lvalue now binds by reference. The argument node and its inferred
type both carry the reference into argument validation and code generation.
Fixed-size lvalues still pass by value. Explicit parameter annotations keep
their existing path.

Final closeout on 2026-10-28: the normal full suite completed with **5,038
passing checks and one shared-native lock failure**, status **1**. The same
declaration test fails at the same assertion on the **unmodified original
baseline `3ef85aa33971632971c80665f4b3dca7d4131dbc`**, with the same
environment and error. The 11 focused and 206 area checks remain valid.
All 18 earlier Clang setup failures were corrected. No introduced failure
was observed. The one unavailable declaration assertion is stated below.
**READY TO MEASURE** is a handoff only; no performance measurement was done.

## Scope and input evidence

The initial worktree was clean. Both HEAD and master were
`3ef85aa33971632971c80665f4b3dca7d4131dbc`. The branch
`fix/goose-r2-r3` was made from that master in the supplied worktree. No
other checkout was made. Master and sibling worktrees were not changed.

The full manifest was read with:

```sh
git show aeef7d0f:docs/goose-r2-verification-wave.md
```

The retained report, results, reproduction, stderr, and source/specification
extract were read with `git show` from
`796b88a5c2519def9437805ed2e38872a56c4c7e`, at these paths:

- `docs/r2-verification/R3.md`
- `test/r2_verification/R3/results.json`
- `test/r2_verification/R3/fixtures/block_untyped.goose`
- `test/r2_verification/R3/logs/block_untyped.stderr`
- `test/r2_verification/R3/source-and-spec.txt`

The expected binding follows specification sections 3.8, 4.1, and 7.2. The
manifest asks for normal untyped reference inference before block argument
validation, with fixed-value copy behavior retained. Only R3 was changed.

## Build and source identity

The normal CMake build uses GCC 14.2.0 on Linux x86-64, Ninja, no built-in
packages, and no debug symbols:

```sh
cmake -S . -B build-r2-r3 -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DGOOSE_BUILTIN_LIBS= -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' \
  -DCMAKE_C_FLAGS_DEBUG='-O0 -g0'
cmake --build build-r2-r3 -j 1
```

`build` is a symlink to `build-r2-r3`, so the test runner's output and cache
use the same build directory. There was one compiler build directory and
one build job. Configure, master build, and fixed build each returned 0;
their stderr files are empty. The exact command arrays, stdout, stderr, and
statuses are in [the evidence directory](evidence/R3/).

The master executable was built before any product change, at the initial
master commit. Its SHA-256 was
`a332bd8cee4599bdff5297ce6fa30b7d793b99e67ff5146da193c9bec318a402`.
[Master provenance](evidence/R3/provenance-master.json) records the clean
product diff, source trees, configuration, and generated version header.

The fixed executable was built from committed product source at
`6485901642df6eea408271594d593108a71e92a9`. Its SHA-256 was
`4147403fe66e1baa9b0d5d4ac8dd5d615ad5073d251010db20abdde865087cdd`.
Its `src` tree is `a27c24de7f3596bb80a91faa29c893b874c6b1a7`.
[Fixed provenance before tests](evidence/R3/provenance-fixed-before.json)
records all product trees and the unchanged CMake configuration. Later
commits add tests, expected warnings, and evidence. They do not change that
product tree. [After-suite provenance](evidence/R3/provenance-fixed-after.json)
confirms the same executable hash and product trees, with a clean product
status. The later documentation commits do not change these product inputs.

## Focused regressions and controls

All new fixtures are in the normal `test/typing`, `test/errors_tc`, and
`test/expected` layout. The capture harness saves exact streams and statuses;
it does not measure performance.

```sh
python3 docs/r2-fixes/evidence/R3/capture.py focused-master \
  python3 docs/r2-fixes/evidence/R3/check.py --exe build/goose --phase master
python3 docs/r2-fixes/evidence/R3/capture.py focused-fixed \
  python3 docs/r2-fixes/evidence/R3/check.py --exe build/goose --phase fixed
python3 docs/r2-fixes/evidence/R3/capture.py focused-area \
  python3 docs/r2-fixes/evidence/R3/check.py --exe build/goose --phase area --area
```

The master and fixed focused commands each ran 11 assertions and returned
0. The master mode requires the exact R3 failure where the fix is needed;
the fixed mode requires the intended final behavior.

| Fixture | Master | Fixed |
| --- | --- | --- |
| `block_untyped_reference` at `-O0`, `-O2` | Exit 1, empty stdout, specific non-fixed `xs` copy error | Exit 0, `3\n3\n3\n`; inferred, typed-reference, and named-function calls update caller storage |
| `block_it_reference` at both levels | Same specific R3 error | Exit 0, `3\n`; implicit `it` updates caller storage |
| `block_mixed_reference` at both levels | Same specific R3 error | Exit 0, exact expected two lines; grow-only array aliases, scalar and fixed array copy, explicit scalar reference aliases |
| `block_reference_controls` at both levels | Exit 0, exact expected output | Same; explicit reference and named-function controls, scalar and fixed-array copies |
| `block_untyped_reference_const`, check | Specific R3 copy error before the block body | Exit 1, intended `cannot assign through this path` const diagnostic |
| `block_untyped_reference_branch`, check | Exit 1, intended implicit-copy diagnostic | Same; a control construct does not infer a storage reference |
| `block_typed_reference_copy`, check | Exit 1, intended implicit-copy diagnostic | Same; explicit value annotation still needs `copy` |

Each positive regression was rejected by the unmodified master executable
for the exact reported reason, with empty stdout, at both optimization
levels. The const regression also reached the exact reported error on
master; the fixed build reaches the intended write check instead. The
negative controls retain their own diagnostic assertions. See
[master results](evidence/R3/master-results.json) and
[fixed results](evidence/R3/fixed-results.json).

The area command checks every typing and storage fixture with
`--roundtrip --check`, plus every typecheck-error fixture whose name
contains `block` or `untyped`. It passed **206 checks**, status 0. It also
checks expected warning markers. Exact per-command streams and statuses
are in [area results](evidence/R3/area-results.json).

Two intermediate test issues are retained:

- The first const fixture lacked an assignment semicolon. The harness
  returned 1 for its parse error. The fixture was repaired before the final
  baseline run. [Initial output](evidence/R3/initial-fixture/).
- The first area run had 205 passing assertions and one warning-expectation
  failure. The shared helper now warns for explicit redundant `&` passed
  to untyped blocks, as it does for named calls. `const_for_control.goose`
  contains two such expanded field arguments. Its two warning markers were
  added, and its first-line `runtime-debug` marker was kept. This was an
  intended diagnostic change, not a rejected program or setup failure.
  [Initial area output](evidence/R3/area-initial-results.json).

## Full suite

Command started after the fixed normal build and passing focused checks:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 python3 docs/r2-fixes/evidence/R3/capture.py full-fixed \
  python3 test/run_tests.py --exe build/goose -j 1
```

The command completed with status **1**, **5,018 passing checks**, and **21
failures**. Full stdout, stderr, command, and status are retained in
[full-fixed.stdout](evidence/R3/full-fixed.stdout),
[full-fixed.stderr](evidence/R3/full-fixed.stderr), and
[full-fixed.json](evidence/R3/full-fixed.json). The exact section counts and
all 21 failing names are in
[full-fixed-summary.json](evidence/R3/full-fixed-summary.json). The outer
stderr file is empty; the runner puts each failed subprocess's stderr and
traceback in its stdout report.

The reported setup failures fall into two groups:

- Eighteen failures show `mise ERROR No version is set for shim: clang`.
  These include native memory backend, the release/debug `codegen_exec`
  checks, the SIMD checks, `jit_clobbers.py`,
  `conditional_shared_layout.py`, and `native_config_definitions.py`.
  The affected clang subprocesses return 1.
- `benchmark declarations`, `benchmark runtime`, and `benchmark checksums`
  show `bench: shared-native benchmark lock unavailable or occupied`.
  The retained runtime assertion records subprocess status 2. These are
  functional tests of the benchmark command in the required full suite;
  they do not establish a performance result for this fix.

No product defect was inferred from these setup failures. At that
checkpoint, baseline checks, tool setup repair, and repeat validation were
deferred under the user GLOBAL HOLD. No baseline compiler invocation or
tool install started during that hold. Final closeout is recorded below.

Before the hold, a retained master compiler was checked without changing
its worktree. Its binary hash matches the R3 verification report, its
product source exactly matches master, and its build configuration matches
this worker's build. See
[retained-baseline-provenance.json](evidence/R3/retained-baseline-provenance.json).
It was used for the final failure comparison after the explicit release.

## F18 hold checkpoint

The user GLOBAL HOLD arrived after the full-suite command had exited.
Inspection found both the suite PID `2442724` and capture PID `2442666`
absent. A further scan found no owned build or test process. No process
needed termination, and no validation command was queued. The state and
inspection are retained in [hold-stop.json](evidence/R3/hold-stop.json) and
[hold-state.json](evidence/R3/hold-state.json).

The F18 checkpoint had **QUEUED BUILDS/TESTS: NONE**. The user later sent
`F18 WINDOW CLOSED` and authorized correctness validation to resume. That
release did not authorize performance measurement or landing.

## Resumed setup and F19 hold checkpoint

The source and executable were checked after the F18 release. The product
source was unchanged from the prior passing focused checks, and the binary
SHA-256 was still
`4147403fe66e1baa9b0d5d4ac8dd5d615ad5073d251010db20abdde865087cdd`.
See [resume provenance](evidence/R3/provenance-resume-before.json). The 11
focused and 206 area assertions were not repeated without a source change.

Clang was selected only for the process, with no global tool setting change:

```sh
python3 docs/r2-fixes/evidence/R3/capture.py clang-setup \
  mise exec clang@23.1.3 -- clang --version
```

This returned 0 and reported Clang 23.1.3. Exact streams and status are in
[clang-setup.stdout](evidence/R3/clang-setup.stdout),
[clang-setup.stderr](evidence/R3/clang-setup.stderr), and
[clang-setup.json](evidence/R3/clang-setup.json). This corrects tool
resolution. It does not prove that the previously affected checks pass.

The setup correction justified one new full-suite attempt:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 python3 docs/r2-fixes/evidence/R3/capture.py full-fixed-clang \
  mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build/goose -j 1
```

The user sent `F19 GLOBAL HOLD` while this long suite was active. The suite
PID `2657611` was stopped before its next case could start. Its owned GCC
and cc1 children, PIDs `2710530` and `2710733`, were also stopped. All three
received SIGTERM and SIGCONT so they could exit. The capture command saved
suite status **-15**. Partial stdout contains the baseline profile header;
it has no completed aggregate check count. This is an interrupted
validation run, not a compiler failure.

The complete command, partial stdout, stderr, and status are retained in
[full-fixed-clang.json](evidence/R3/full-fixed-clang.json),
[full-fixed-clang.stdout](evidence/R3/full-fixed-clang.stdout), and
[full-fixed-clang.stderr](evidence/R3/full-fixed-clang.stderr). The process
record is in [f19-hold-stop.json](evidence/R3/f19-hold-stop.json). A further
worktree-scoped scan found no owned active build or test. See
[f19-hold-state.json](evidence/R3/f19-hold-state.json).

**QUEUED BUILDS/TESTS: NONE.** Corrected-environment full-suite completion,
master checks for the exact remaining failures, and final classification
were deferred until an explicit `F19 WINDOW CLOSED` message. No baseline
check, rebuild, focused check, install, or new suite started while that hold
was active.

## Comparison hold checkpoint

The user sent `F19 WINDOW CLOSED` and authorized correctness work to resume.
The worktree was clean on `fix/goose-r2-r3`, at
`1c5b32bef34dd84ddc75a440b96751e285084193`. Master was unchanged. Product
source and binary still matched the earlier passing focused checks. See
[provenance-final-before.json](evidence/R3/provenance-final-before.json).
The passing focused checks were retained without repetition.

The next full-suite attempt used the corrected process environment:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 python3 docs/r2-fixes/evidence/R3/capture.py full-final \
  mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build/goose -j 1
```

The user issued `GLOBAL HEAVY-WORK HOLD` for the Starshine versus Binaryen
comparison while that suite was active. The suite root PID `2734223` was
stopped to prevent another case from starting. Its active functional-test
script PID `2961878` and Goose child PID `2962956` were also stopped. All
three received SIGTERM and SIGCONT. The captured suite status is **-15**.
No aggregate check count was printed. Partial stdout has the baseline
profile header; outer stderr is empty. No additional test result is inferred
from the work the interrupted process had performed.

The command and partial streams are retained in
[full-final.json](evidence/R3/full-final.json),
[full-final.stdout](evidence/R3/full-final.stdout), and
[full-final.stderr](evidence/R3/full-final.stderr). The owned process tree
was inspected without a cwd or process-group limit. A further scan used
owned command paths and the suite's inherited `GOOSE_HOME` to check for
orphan children in other directories. No orphan or active owned heavy
process remained. See [comparison-hold-stop.json](evidence/R3/comparison-hold-stop.json)
and [comparison-hold-state.json](evidence/R3/comparison-hold-state.json).

**Active builds/tests/benchmarks: NONE. QUEUED HEAVY WORK: NONE** at that
checkpoint. No
baseline check, rebuild, compiler invocation, install, benchmark workload,
or new test command started while that hold was active. Full-suite completion under
Clang 23.1.3 and exact baseline-failure classification were deferred until
an explicit `COMPARISON WINDOW CLOSED` message. The earlier unset-shim
failure evidence is preserved. No unverified failure is called pre-existing.

## Final closeout on 2026-10-28

The user explicitly released the comparison hold. The worktree was clean at
`fc56fb1e402f73b80891b9f98140c0b97495b58b`, on `fix/goose-r2-r3`. Current
master had advanced to `67ad0726167292029f3dce9c28e370db48e625cc`. The fix
was not rebased, and that newer master was not used as the baseline. All
comparisons use the original baseline **`3ef85aa33971632971c80665f4b3dca7d4131dbc`**.

There was 30 GB free before the suite. The existing compiler build directory
used 412 MB. It was reused, with one build job permitted. No compiler build,
executable copy, second build directory, or cleanup was needed.

Clang resolution was checked with:

```sh
python3 docs/r2-fixes/evidence/R3/capture.py closeout-clang-setup \
  mise exec clang@23.1.3 -- python3 -c \
  'import json,shutil,subprocess; clang=shutil.which("clang"); print(json.dumps({"clang":clang,"python":shutil.which("python3")},indent=2)); raise SystemExit(subprocess.run([clang,"--version"]).returncode)'
```

It returned **0**, resolved Clang through
`/home/dev/.local/share/mise/installs/clang/23.1.3/.mise-bins/clang`, and
reported Clang 23.1.3. No global tool setting changed. The exact streams and
status are in [closeout-clang-setup.json](evidence/R3/closeout-clang-setup.json),
[stdout](evidence/R3/closeout-clang-setup.stdout), and
[stderr](evidence/R3/closeout-clang-setup.stderr).

The product source, executable, all seven focused fixtures, and their four
expected-output files matched the retained passing run. The hashes are in
[closeout-input-identity.json](evidence/R3/closeout-input-identity.json).
Thus the 11 focused checks were retained without repetition. The 206 area
checks remain earlier evidence, and the final full suite covers that area
again through its normal runner.

The complete normal suite ran after the existing normal build:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 python3 docs/r2-fixes/evidence/R3/capture.py full-closeout \
  mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build/goose -j 1
```

It returned **1**, with **5,038 passing runner checks and one failure**:
`driver, diagnostics and language server: FAIL benchmark declarations`.
The complete command, streams, status, exact section counts, and failing
name are in [full-closeout.json](evidence/R3/full-closeout.json),
[stdout](evidence/R3/full-closeout.stdout),
[stderr](evidence/R3/full-closeout.stderr), and
[full-closeout-summary.json](evidence/R3/full-closeout-summary.json).
Outer stderr is empty; the runner includes subprocess stderr in stdout.

The remaining failure occurs in `test/bench_declarations.py`, at the
line 91 call to `invoke` and its line 25 diagnostic assertion. The test
expects `bench results cannot be index-qualified integers`; it instead
observes `bench: shared-native benchmark lock unavailable or occupied`.
This is not classified as a product defect.

The same test function was then run on the verified original-baseline
compiler, with matching Clang and test environment:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 GOOSE_HOME="$PWD/build/goose-home" GOOSE_GFX_HEADLESS=1 \
  python3 docs/r2-fixes/evidence/R3/capture.py original-baseline-bench-declarations \
  mise exec clang@23.1.3 -- python3 test/bench_declarations.py \
  /home/dev/.t3/worktrees/goose/t3-07d5c015/build-r2-verify/goose
```

It also returned **1**, at those same lines, with the same shared-native
lock error. Its stdout is empty; its full assertion and subprocess stderr
are in [original-baseline-bench-declarations.stderr](evidence/R3/original-baseline-bench-declarations.stderr).
The [command/status](evidence/R3/original-baseline-bench-declarations.json)
and [stdout](evidence/R3/original-baseline-bench-declarations.stdout) are
also retained. No full baseline suite was needed.

The reused baseline compiler has SHA-256
`d3f7d160782eaef5bcdb5dd5f4e2952fa8640f97d2eaa389f39121ffac729951`.
Its product source still exactly matches the original baseline, and its
normal build configuration matches this worker's configuration. The
declaration-test script also matches the original baseline byte for byte.
These checks are in [original-baseline-closeout-provenance.json](evidence/R3/original-baseline-closeout-provenance.json).
No sibling worktree was changed.

Final classification:

- **Corrected setup errors:** all 18 earlier unset-Clang-shim failures now
  pass in the completed full suite. The earlier evidence remains intact.
- **Observed on the original baseline:** the one named declaration test
  fails with the shared-native lock error on both versions. This is an
  environment failure, not an introduced code failure. The lock was not
  bypassed, removed, or changed.
- **Expected baseline regression failures:** the six positive R3 runs and
  the const diagnostic case still have their specific failing-first
  evidence; the corresponding fixed checks passed. The other four focused
  assertions are controls.
- **Introduced failures observed:** none.
- **Unavailable check:** the declaration script cannot complete its expected
  index-qualified-result diagnostic assertion in this environment. The
  suite is not claimed to be fully green. Earlier `benchmark runtime` and
  `benchmark checksums` lock failures did not recur in the completed run.
- **Normal coverage limits:** the runner skipped execution of 31 native-layer
  fixtures, 45 JIT fixtures unsupported by TinyCC, two threaded JIT samples,
  and five samples without built-in audio/gfx/physics/ui layers.
  Huge-page and Windows commit-limit checks
  were also skipped as stated in the raw output. No GPU work was run.

[closeout-classification.json](evidence/R3/closeout-classification.json)
records the comparison, counts, exact earlier setup-failure names, and
limits. [Before-suite provenance](evidence/R3/provenance-closeout-before.json)
and [after-suite provenance](evidence/R3/provenance-closeout-after.json)
confirm the same clean product source trees and executable hash
`4147403fe66e1baa9b0d5d4ac8dd5d615ad5073d251010db20abdde865087cdd`.
The binary remains the normal build of product source commit
`6485901642df6eea408271594d593108a71e92a9`, whose `src` tree is
`a27c24de7f3596bb80a91faa29c893b874c6b1a7`. Later commits change evidence
and documentation only. No unresolved source/executable mismatch remains.

## Cost analysis and measurement handoff

This is a compiler path change. No runtime implementation or shared helper
implementation changed. The following costs are from source inspection;
they are not measurement results.

- Every untyped block argument now calls `RefArg` once. Rvalues short-circuit
  the lvalue test. Scalars and fixed arrays use a size-class test, with no
  new node, argument copy, or array-content copy. Struct and enum size
  classes use instance metadata. A variant's size-class test can walk its
  fields, as the existing helper already does for named calls.
- For a new reference, the helper tests the size class in
  `IsNonFixedLValue`, then in `Referenceable`; `AutoRef` calls
  `Referenceable` again. A variable-class variant can therefore walk its
  type's fields three times. A resizable field can walk its containing
  field path twice through `FieldsInFrame`. These costs grow with type
  field count or field-path depth, not array length. They are existing
  helper checks reached by the new caller. Keeping the helper unchanged
  preserves its storage checks and limits the fix to block inference.
- A newly bound non-fixed lvalue needs the existing `AutoRef` path: one
  synthetic unary AST node, one reference type node, and its reference
  detail, plus normal AST tracking. A qualified value can also need a plain
  type node. Writable-reference flow metadata follows the existing helper.
  If a deferred root checkpoint needs to save a variable on its first
  writable-reference update, `Writing(VarDef*)` inserts a saved `VarDef`
  into that checkpoint's map. This can allocate a map entry and copy the
  variable's owned metadata. It is needed for rollback; its copy cost
  follows metadata size, not array contents. No checkpoint copy is needed
  when that guard is inactive or the write was already recorded.
  These compiler allocations are required to represent the binding; no
  backing array contents are copied. Existing argument vectors are reused.
- A written redundant `&` on a non-fixed argument can now produce a warning
  in the untyped block path. Constructing its diagnostic can allocate text.
  Rendering its argument also follows the expression's written path. This
  preserves the named-call diagnostic rule. Existing reference arguments
  otherwise remain references. The new call passes the existing node and
  `Val` by reference; it adds no argument-vector or `Val` copy and no extra
  expression-check pass.
- Annotated block parameters do not run the added call. Named-function
  values return through `ResolveCall` before the changed code. Other shared
  `RefArg` callers (named calls, receivers, and defaults) retain their code
  and call count. The helper itself was not changed.
- Code generation receives an ordinary reference node and reference
  parameter type. Passing the new binding has the normal pointer/header
  reference cost. There is no added runtime array copy. Runtime speed,
  allocation deltas, peak memory, and compiler code size remain unmeasured.

The coordinator must measure this change against master under the global
lease. A clear loss parks the fix. Proposed common, valid workloads are:

1. Compile/typecheck a block-heavy scalar and fixed-array control, based on
   `block_reference_controls.goose`, to check the added size-class tests.
2. Compile/typecheck field-iteration and block-forwarding code, based on
   `const_for_control.goose` and `test/typing/typecheck.goose`, to check shared
   use of untyped block parameters, reference arguments, and diagnostics.
3. Check end-to-end compiler time, allocations/peak memory, and executable
   size in the coordinator's normal compiler workload set. Use native
   runtime checks on common accepted programs if needed. Master rejects
   the new R3 regression inputs, so they cannot supply a direct successful
   runtime A/B comparison; use the existing typed-reference control for
   that comparison.

No separate benchmark workload, performance comparison, measurement lease,
agent, Claude call, PR, push, master update, or upstream filing was used by
this worker. The required full suite runs existing functional benchmark
command tests. Their printed values and the runner's elapsed-time line are
retained as raw test output; they are not performance evidence for this fix.

**READY TO MEASURE.** The normal full-suite attempt and original-baseline
failure classification are complete, with the one environment limit stated
above. Proposed workloads include scalar/fixed-array block controls,
field iteration and forwarding, nested field paths and variant type fields,
and the coordinator's normal compiler workloads for runtime, memory,
allocations, and code size. This is a handoff only. No measurement, lease
transfer, landing, or further work is implied.
