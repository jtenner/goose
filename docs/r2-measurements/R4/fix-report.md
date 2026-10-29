# R4: resolved generic block slice parameter

The fix uses the resolved block parameter type to permit an array branch
join at a slice destination. It changes one condition in
`src/typecheck_calls.h:3815`. The existing explicit-annotation guard remains:
an untyped parameter and a resolved fixed-array parameter still reject
arrays of different lengths. No shared join or conversion routine changed.

Work branch: `fix/goose-r2-r4`.
Original baseline: **`3ef85aa33971632971c80665f4b3dca7d4131dbc`**.
The supplied worktree was clean and HEAD matched that baseline before branch
creation. Master at closeout start was `67ad0726167292029f3dce9c28e370db48e625cc`.
It was not used for the comparison. This branch was not rebased or expanded
for its changes.

The full manifest at `aeef7d0f:docs/goose-r2-verification-wave.md` and the
retained R4 report/evidence at
`2010ad53b7f903e5b872b9b3c7b6dd1787223963` were read with `git show`.
Only R4 was implemented. The fix is at the narrowest owning layer: the
block-call destination gate. It reuses `ptypes[i]`, which the same loop has
already resolved and validated. Alias names in block annotations are
resolved before this pass (`src/resolve.h:1` and `:301`); generic bindings
need the destination after substitution here.

Validation is complete with explicit setup limits: the final full normal
suite completed, **5024 checks passed and five failed, exit 1**. Each exact
remaining failure was also observed with the unmodified original-baseline
compiler and the same test functions and tool environment. All five concern
the shared-native lock. They are concurrency/setup failures, not R4 product
defects. Their success path in the fixed full run is not claimed.

Source, executable, and tool identity:

- Frozen product/test revision:
  `320b5cc664b751e2e4dcf4ca1e5982db69c380cc`.
- Fixed compiler SHA-256:
  `1e344df8e1b13cdcd21d448bd0b117712992e629516c3ad8ed52571cfbe43060`.
  Generated version: `v2026.3-441-g320b5cc6`.
- The product and test source still match that frozen revision. All 15
  focused fixture hashes and the compiler hash match the passing focused
  evidence. Those checks were retained without another execution.
- The final full run used this exact existing executable after its normal
  build. No product source or binary changed during closeout. Later commits
  contain report/evidence changes only.
- Linux x86-64, GCC 14.2.0, CMake 4.4.4, Ninja 1.13.2, Python 3.13.5.
  Clang 23.1.3 was selected with process-scoped `mise exec`. Its version probe
  exited 0. Tool paths, streams, and status are in `closeout-tools.*`.
  Global tool settings were not changed.
- One existing build directory, `build`, was used. Configuration was Debug
  with `-O0 -g0` and empty `GOOSE_BUILTIN_LIBS`. Configuration, the original
  baseline build, and the fixed build all exited 0 with empty stderr.
- The original failing-first compiler hash was
  `b366c12d518c35c7b425cb9d7b1ff9757a38f68545bf7fdcf8b37bad1ac9725a`.
  Its empty product diff against the original baseline and its configuration
  are recorded in `baseline-provenance.json`.
- For the remaining-failure comparison, the retained verification compiler
  at `/home/dev/.t3/worktrees/goose/t3-c011e083/build-r2-verify/goose` was reused.
  Its SHA-256 is
  `57821e18c938f120d6175fddb7c594af8817a89f6c5b0f85ed045cd257926ae3`.
  This exactly matches the retained verification report. Its configuration,
  product source, and relevant test functions match the original baseline.
  The normal runner's bytes match this worker's runner. No new baseline build
  or executable copy was made. No sibling source was changed.
- `closeout-before-provenance.json`, `closeout-after-provenance.json`,
  `closeout-master-provenance.json`, and `closeout-integrity.json` record the
  source/binary checks. The final integrity check again verified both binary
  hashes, the original-baseline source, and the one-file product diff.

The regression uses valid arrays that live through the block call. `T` is
bound to `i64[:]`; spec sections 3.10 and 6.4 permit whole-array slice joins
at that destination.

- `test/typing/block_generic_slice_join.goose` selects arrays of lengths 2
  and 3 on the true and false paths. It checks each length and first element,
  writes through the slice, then checks the original arrays. Expected output
  is `2 1\n11 3\n3 3\n1 13\n`. This checks storage views as well as acceptance.
- Before the product fix, that same fixture parsed, then exited 1 with empty
  stdout and `branches have mismatched types: i64[2] vs i64[3]`. This happened
  for `--roundtrip --check`, `-O0`, and `-O2`. It is the intended R4 failure.
  After the fix all three checks passed with the required output.
- `block_generic_slice_join_controls.goose` checks concrete slice
  annotations, generic explicit slice branches, scalar generic parameters,
  and equal-length fixed-array generic parameters. Both branch choices run.
  All checks pass on the baseline and fixed compiler.
- `test/errors_tc/block_generic_array_join.goose` requires the exact
  array-type mismatch for `T = i64[2]`. Both baseline and fixed compilers
  exit 1 with that diagnostic after parsing. This is a rejection control.
- The area checks also include five existing positive fixtures and seven
  existing rejection fixtures. These cover slice destinations, branch and
  reference parameters, empty-array arguments, and the other array-join
  callers, including untyped block and named parameters. A positive fixture
  gets roundtrip/typecheck and TinyCC execution at Goose O0/O2. A rejection
  fixture must parse and fail typechecking with its marked diagnostic.

| Check | Count | Exit/status |
| --- | --- | --- |
| Focused original baseline | 29/29 required observations | 0; three observations require the R4 fixture's exact failure |
| Focused fixed compiler | 29/29 | 0; 21 positive checks and eight rejection checks |
| First full run, unset Clang shim | 5006 passed, 23 failed | 1; 18 Clang setup failures and five lock failures |
| Final full normal run, Clang selected | 5024 passed, five failed | 1; only the five lock failures remain |
| First original-baseline function comparison | Five script passes, one failure | Comparison harness 1 because only compatibility reproduced at that point |
| Targeted original-baseline retry | One script pass, four failures | Comparison harness 0; all four requested failures matched |

The first focused harness run reported 26/29 because it rejected the two
warnings declared by `branch_reference_parameters.goose`. Its compiler calls
all exited 0 with the correct output. The harness was corrected to match
declared warnings. The final baseline observations and fixed results above
use that corrected check. `initial-baseline-*` retains the initial evidence.
This was a local harness error, not a compiler defect.

The first full run found an installed but inactive Clang shim. Its error was
`mise ERROR No version is set for shim: clang`, exit 1. The 18 affected checks
were native memory backend; release/debug `codegen_exec.goose`; SIMD levels
2/1/0 for `simd_versions.goose` and `stdlib_base64.goose`; SIMD levels 2/1/0 at
Goose O2/O0 for `simd_mul_add.goose`; and `jit_clobbers.py`,
`conditional_shared_layout.py`, and `native_config_definitions.py`.
None recur after process-scoped Clang selection. Earlier logs were preserved.

These exact remaining names were observed on both the fixed full suite and
the **unmodified original baseline**, with
`shared-native benchmark lock unavailable or occupied` in their output:

| Full-suite failure name | Same baseline test script | Baseline evidence | Script exit |
| --- | --- | --- | --- |
| benchmark declarations | `test/bench_declarations.py` | `original-master-pending-lock-command-0.stderr` | 1 |
| benchmark runtime | `test/bench_runtime.py` | `original-master-pending-lock-command-1.stderr` | 1 |
| benchmark checksums | `test/bench_checksums.py` | `original-master-pending-lock-command-2.stderr` | 1 |
| benchmark thermal | `test/bench_thermal.py` | `original-master-pending-lock-command-3.stderr` | 1 |
| benchmark compatibility | `test/bench_compatibility.py` | `original-master-closeout-lock-command-5.stderr` | 1 |

`recheck_locks.py` extracts and invokes the unchanged full-suite functions
`bench_declarations`, `bench_runtime`, and `bench_compatibility`. Each nested
script's command, streams, and exit status are saved. The first comparison
reproduced compatibility while the other functions passed. It did not prove
all five failures. The retry invoked only the unresolved declarations/runtime
functions and reproduced all four remaining names. The runtime function also
runs the pure report test, which passed in both attempts. Across the two
attempts, 11 script processes produced six passes and the five distinct
required failures. Lock availability changed naturally; a read-only snapshot
before the retry showed no held lock. No lock state was forced, bypassed, or
removed. There is no assumption that contention stayed constant between tests.
`closeout-failure-classification.json` records the combined proof and limits.

The final normal suite also reports its normal skips: 31 native-module
fixtures without built-in layers; 45 TinyCC-unsupported fixtures; two sample
JIT skips; five native-module sample skips; huge pages unavailable; and the
Windows-only commit-limit check. Exact names are in `closeout-full.stdout`
and `closeout-summary.json`. No GPU execution was added. Validation covers
this Linux x86-64 configuration. The full suite is not an all-pass result;
its five lock-dependent success paths remain unavailable in that run.

Historical build and focused commands, from this worktree root:

```sh
python3 docs/r2-fixes/evidence/R4/capture.py baseline-configure cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS= '-DCMAKE_CXX_FLAGS_DEBUG=-O0 -g0' '-DCMAKE_C_FLAGS_DEBUG=-O0 -g0'
python3 docs/r2-fixes/evidence/R4/capture.py baseline-build cmake --build build -j1
python3 docs/r2-fixes/evidence/R4/capture.py baseline-focused-run python3 docs/r2-fixes/evidence/R4/focused.py baseline
python3 docs/r2-fixes/evidence/R4/capture.py fixed-build cmake --build build -j1
python3 docs/r2-fixes/evidence/R4/capture.py fixed-focused-run python3 docs/r2-fixes/evidence/R4/focused.py fixed
```

Completed closeout commands:

```sh
python3 docs/r2-fixes/evidence/R4/provenance.py closeout-before
python3 docs/r2-fixes/evidence/R4/capture.py closeout-full env CMAKE_BUILD_PARALLEL_LEVEL=1 mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build/goose -j1
python3 docs/r2-fixes/evidence/R4/provenance.py closeout-after
python3 docs/r2-fixes/evidence/R4/capture.py closeout-master-locks env CMAKE_BUILD_PARALLEL_LEVEL=1 mise exec clang@23.1.3 -- python3 docs/r2-fixes/evidence/R4/recheck_locks.py original-master-closeout /home/dev/.t3/worktrees/goose/t3-c011e083/build-r2-verify/goose
python3 docs/r2-fixes/evidence/R4/capture.py closeout-master-pending env CMAKE_BUILD_PARALLEL_LEVEL=1 mise exec clang@23.1.3 -- python3 docs/r2-fixes/evidence/R4/recheck_locks.py original-master-pending /home/dev/.t3/worktrees/goose/t3-c011e083/build-r2-verify/goose pending
```

All command captures are in `evidence/R4/`, relative to this report. Each
capture saves stdout, stderr, and status. The full runner's stderr stream is
empty; nested stderr and tracebacks are included in its stdout. Raw logs
retain the runner's own progress output. No performance conclusion is drawn
from it. Earlier F19 and comparison holds stopped two Clang suite
attempts with SIGTERM: child status -15, capture shell status 241. Those
partial logs and process records are retained as `fixed-full-clang.*`,
`fixed-full-final.*`, `F19-termination.json`, and
`comparison-termination.json`. They do not stand for completed validation.
The later `closeout-full.*` run is complete, so no full-suite work is deferred.

Cost analysis and performance handoff:

- The changed gate is in `TypeCheck::CheckFunValCall` for inline block calls.
  For an annotated parameter, it reads `ptypes[i]->kind` in place of
  `params[i].type->kind`. Resolution, validation, and storage of `ptypes[i]`
  already occur in the same loop. The gate adds no heap allocation, copy,
  substitution, traversal, or recomputation. Work at that gate is constant
  per parameter. The existing call loop remains linear in parameter count;
  no new work scales with array length or branch payload size.
- Concrete and generic block parameters share this path. Untyped parameters
  retain the original short-circuit rejection check. Named function-value
  calls return through `ResolveCall` before the changed code. Shared
  `NoArrayJoin`, `RefSliceArgs`, `ViewedWhole`, `CheckArg`, runtime, and code
  generation routines are unchanged.
- A newly accepted generic join proceeds through the existing slice
  conversion and branch checking used for concrete slice destinations.
  This is required acceptance work on a program master previously rejected.
  No new adaptation algorithm or runtime array copy is added. The regression
  checks both storage views by writing through them. These are source cost
  statements, not measured allocation, memory, time, or code-size results.
- Proposed coordinator workloads: typecheck/compile many concrete and generic
  trailing-block calls, with scalar, untyped, fixed-array, and explicit-slice
  controls that both revisions accept. Include `branch_slice_joins.goose`
  and `block_generic_slice_join_controls.goose`. Check the newly accepted
  regression separately: master rejects it and cannot supply an equivalent
  successful runtime baseline. Compare against original baseline
  `3ef85aa33971632971c80665f4b3dca7d4131dbc`; a clear measured loss parks the fix.

Only authorized correctness tests and their existing functional fixtures
were executed. No extra benchmark workload, performance comparison,
calibration, lease operation/transfer, PR, push, landing, upstream report,
new worker, or second checkout was made. Free disk was checked before the
full run; no other worker's files or needed artifact was deleted.

**READY TO MEASURE.** This is a handoff only. No performance measurement is
claimed, and no further validation is queued.
