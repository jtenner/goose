# R7: a break value that leaves control flow creates no break exit

R7 is fixed. The completed full suite passed 5,058 checks and reported two
shared-native lock failures. Both named functional scripts then passed on
unmodified original baseline and fixed compilers after the lock condition
cleared. All three later driver scripts that the failed group had skipped
also passed. No product failure remains observed. The full-suite process
still has exit status 1 in the retained record; it is not reported as an
uninterrupted green run.

## Scope and baseline

The implementation branch is `fix/goose-r2-r7`, based on original baseline
`3ef85aa33971632971c80665f4b3dca7d4131dbc`. The supplied worktree was clean,
and HEAD and master both named that commit before work began.
Current master is `67ad0726167292029f3dce9c28e370db48e625cc`. The fix was not
rebased, merged, or expanded to that newer master. All baseline checks in
this report use the **unmodified original baseline**, not current master.
Only `src/typecheck_flow.h` changes in product source.

The full manifest was read with
`git show aeef7d0f:docs/goose-r2-verification-wave.md`.
The retained report, results, and source trace were read with `git show` from
`87bc87cfdda9c68f9e03afc1c297f2c596310530`, at
`docs/r2-verification/R7.md`, `docs/r2-verification/evidence/R7/results.json`,
and `docs/r2-verification/evidence/R7/source-excerpts.txt`.
Copies of the manifest and raw results are under [evidence/R7](evidence/R7).
No agent, Claude, PR, push, landing, upstream filing, GPU execution,
performance trial, or extra benchmark workload was used. Existing benchmark
functional test scripts ran only as authorized correctness checks. Their
internal samples are not R7 performance evidence. No measurement lease was
requested or transferred.

## Fix and coverage

Evaluation of `loop { break { return 7; 3 }; };` returns 7 before the break
can occur. The original checker recorded a false break exit and, in value
contexts, a false `void` break value. This is valid, reachable input: `main`
calls the affected function. The specification's rule for proven exits also
requires an unknown call after this construct to be skipped.

`CheckBreak` now returns after value checking when control flow has left.
It records no value metadata, branch-list entry, type join, or exit for that
break. The valued/valueless mixing check runs after evaluation, when the
checker knows whether a valued exit exists. `NoteBreak` applies its existing
reachability guard before setting `hasbreak`. These are the narrow owners of
break value and exit records. There is no wider flow or backend change, and
`CheckBreak` is the only caller of `NoteBreak`.

Nine positive fixtures are in `test/typing/break_value_return_*.goose`, with
expected output under `test/expected`. Eight detect R7; the ninth contains
scalar and direct-return controls. Four negative fixtures are under
`test/errors_tc`: two reachable-suffix controls and two mixed-break controls.

| Cases | Original baseline | Fixed behavior |
| --- | --- | --- |
| `break_value_return_loop`, `break_value_return_block` | Exit 1: `function get can fall off the end without returning value(s)` | Compile; print `7` |
| Corresponding `_suffix` cases | Exit 1: `unknown function: unknown` | Compile; skip suffix; print `7` |
| Corresponding `_join` cases | Exit 1: `branches have mismatched types: void vs i64` | Return branch prints `7`; scalar break branch prints `9` |
| `break_value_return_valueless_before`, `break_value_return_valueless_after` | Exit 1: `this construct mixes valueless and valued breaks` | Accept both bare-break orders; exact `7`/`9` output |
| `break_value_return_controls` | Accept; exact output `7, 7, 3, 5` on separate lines | Same |
| `break_value_reachable_loop_suffix`, `break_value_reachable_block_suffix` | Reject with exact unknown-function error | Same |
| `break_value_mixed_bare_first`, `break_value_mixed_valued_first` | Reject with exact mixed-break error | Same |

Each positive defect case failed before the product fix for the specified
reason and passed with the fix. The negative cases are controls, not claimed
new baseline defects. The two mixed-break controls were added during final
coverage review because the mixing check moved. Both parsed and round-tripped
before giving the exact required rejection on fixed and original compilers.
Shared consumers also retain normal area/full-suite coverage, including
`break_exit_flow`, `break_value_resizable`, and `break_value_roots`.

## Build and test results

The normal compiler build uses one existing CMake build directory:

```sh
cmake -S . -B build-r2-r7 -G Ninja -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS= -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_C_FLAGS_DEBUG='-O0 -g0'
cmake --build build-r2-r7 -j 1
```

Configure and both initial baseline/fixed builds exited 0. The build uses
GNU C/C++ 14.2.0 on Linux x86-64. Test programs run at Goose `-O0` and `-O2`.
The full suite also runs generated C with native GCC and the targeted Clang
checks. No debug symbols or second compiler build tree were added.

| Validation | Result | Raw evidence |
| --- | --- | --- |
| Original R7 baseline harness | 13/13 assertions, including eight expected defect rejections | [baseline-focused.json](evidence/R7/baseline-focused.json) |
| Fixed R7 harness | 29/29: nine positive checks, eighteen exact-output TinyCC runs, two negative checks; harness exit 0 | [fixed-focused.json](evidence/R7/fixed-focused.json) |
| Retained typing-area run | 1,974/1,974; exit 0 | [area-focused.json](evidence/R7/area-focused.json) |
| Added mixed-break controls, fixed | 2/2 exact rejections with roundtrip checks | [oct28-mixed-controls.json](evidence/R7/oct28-mixed-controls.json) |
| Added mixed-break controls, original baseline | 2/2 exact rejections with the same fixture hashes | [baseline mixed controls](evidence/R7/original-baseline-comparison/original-baseline-mixed-controls.json) |
| Completed final full suite | 5,058 passed; two lock failures; exit 1 | [summary](evidence/R7/oct28-complete-suite-summary.json), [stdout](evidence/R7/oct28-complete-suite.stdout), [stderr](evidence/R7/oct28-complete-suite.stderr), [command/status](evidence/R7/oct28-complete-suite.json) |

The completed full-suite command, with process-scoped setup, was:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 mise exec clang@23.1.3 -- python3 docs/r2-fixes/evidence/R7/capture.py oct28-complete-suite python3 -u test/run_tests.py --exe /home/dev/.t3/worktrees/goose/t3-4fea4c89/build-r2-r7/goose -j1
```

Tool resolution was checked with
`mise exec clang@23.1.3 -- clang --version` and
`mise exec clang@23.1.3 -- which clang`. Both exited 0 and resolved installed
Clang 23.1.3. No global tool setting changed. Setup and frozen identities are
in [oct28-before-suite-provenance.json](evidence/R7/oct28-before-suite-provenance.json)
and [oct28-complete-suite-provenance.json](evidence/R7/oct28-complete-suite-provenance.json).
The normal suite uses its own `build/` generation/cache paths; these are not
another compiler build. Free space was 30 GB before the final work. Existing
outputs were reused, and no other worker's files were changed or removed.

### Exact failures and original-baseline comparison

The full-suite failures were exactly:

- `driver, diagnostics and language server: FAIL benchmark declarations`
- `driver, diagnostics and language server: FAIL benchmark runtime`

Both reported `bench: shared-native benchmark lock unavailable or occupied`.
The Goose command exited 2. The declaration test expected a compile
diagnostic before its assertion failed; the runtime test failed at its first
`invoke` call. These are resource/setup failures, not R7 product defects.
The runtime group returns at its first failed script, so its three later
scripts also needed the focused completion below.

All fixed work and full-suite evidence were committed before temporarily
loading original baseline `3ef85aa33971632971c80665f4b3dca7d4131dbc` into the
**same supplied worktree**. HEAD, clean status, and an empty full tracked diff
were verified. No extra checkout was created and no master ref was changed.
The baseline was built in `build-r2-r7` with `-j1` and the same cache/flags.
The tested fixed compiler was moved within that directory, not copied, so it
could be restored byte for byte after comparison.

The exact unchanged `test/bench_declarations.py` and `test/bench_runtime.py`
scripts were run through the retained
[capture wrapper](evidence/R7/original-baseline-comparison/capture_test_function.py).
It calls `runpy.run_path` with the normal arguments and records completed
`subprocess.run` results before returning them unchanged. It preserves each
child's stdout, stderr, status, and JSON artifact before temporary cleanup.
The test functions and their assertions are not edited. Each invocation used
process-scoped `mise exec clang@23.1.3`, `CMAKE_BUILD_PARALLEL_LEVEL=1`,
`GOOSE_HOME=<worktree>/build/goose-home`, and `GOOSE_GFX_HEADLESS=1`.
PATH, script hashes, and these environment values match the fixed follow-up.
PATH also matches the completed full-suite process. See
[baseline build/source identity](evidence/R7/original-baseline-comparison/tested-baseline-provenance.json)
and [final validation](evidence/R7/oct28-final-validation.json).

The lock condition cleared before these comparisons. Both original-baseline
scripts passed, and both then passed on the fixed compiler. Thus the full
suite's lock failures were **not reproduced on original baseline**, and are
not called pre-existing master code failures. Contention was not forced and
the shared lock was not bypassed or removed. The exact earlier occupied lock
state is not claimed to have been reproduced. The passing fixed follow-up
closes the named blocked checks under available resources.

| Existing functional script | Original baseline | Fixed follow-up |
| --- | --- | --- |
| `bench_declarations.py` | Exit 0; 43 checks | Exit 0; 43 checks |
| `bench_runtime.py` | Exit 0; 38 checks | Exit 0; 38 checks |
| `bench_checksums.py` | Not needed for the two named failures | Exit 0; 6 complete-result cases |
| `bench_thermal.py` | Not needed for the two named failures | Exit 0; 11 scripted scenarios, 5 failure-evidence scenarios, monitor checks |
| `bench_report.py` | Not needed for the two named failures | Exit 0; statistics, hashes, canonical identity, JSON and CSV checks |

Raw fixed follow-up records use `evidence/R7/oct28-fixed-<script stem>.*`.
Raw baseline records use
`evidence/R7/original-baseline-comparison/original-baseline-<script stem>.*`.
The completed full attempt and all five follow-ups are retained. No further
full-suite run or R7 focused repetition was needed: the product source and
tested fixed executable stayed identical, and the two new controls are also
covered by the completed full suite's 1,877 typecheck-error checks.

### Corrected setup errors and earlier attempts

The first full attempt had 5,038 passed checks and 20 failures. Eighteen were
caused by the unset Clang mise shim, with
`mise ERROR No version is set for shim: clang`. The corrected completed suite
cleared all eighteen. Their exact names were:

- `native memory backend`
- `cgen-clang-release codegen_exec.goose`
- `cgen-clang-debug codegen_exec.goose`
- `simd2-clang simd_versions.goose`
- `simd1-clang simd_versions.goose`
- `simd0-clang simd_versions.goose`
- `simd2-clang stdlib_base64.goose`
- `simd1-clang stdlib_base64.goose`
- `simd0-clang stdlib_base64.goose`
- `mul_add-simd2-clang-O2 simd_mul_add.goose`
- `mul_add-simd1-clang-O2 simd_mul_add.goose`
- `mul_add-simd0-clang-O2 simd_mul_add.goose`
- `mul_add-simd2-clang-O0 simd_mul_add.goose`
- `mul_add-simd1-clang-O0 simd_mul_add.goose`
- `mul_add-simd0-clang-O0 simd_mul_add.goose`
- `jit_clobbers.py`
- `conditional_shared_layout.py`
- `native_config_definitions.py`

The other two were the lock failures described above. Earlier full-suite
attempts stopped for the F19 hold and the comparison hold have status `-15`;
their partial logs remain in `fixed-full-suite-clang23.*` and
`final-full-suite-clang23.*`. The first October 28 attempt was stopped with
status `-15` to add the missing mixed-break controls before freezing the final
test set; see `oct28-coverage-stop.json` and `oct28-full-suite.*`. None of
these partial attempts is counted as a completed suite.

Two small evidence harness errors were corrected and retained. The first
baseline harness expected different wording for two actual diagnostics; its
10/12 assertion result is in `baseline-first-harness.json`, followed by the
correct 13/13 result. An earlier logging wrapper overwrote fixed/area raw
JSON with command status, so those checks were repeated once to repair the
evidence. During final baseline comparison, the capture driver initially
required a lock failure, but the declaration script passed. That incorrect
driver assertion is recorded in
[capture-assumption-correction.json](evidence/R7/original-baseline-comparison/capture-assumption-correction.json).
The passing declaration test was retained and not repeated. These are
harness/setup errors, not compiler defects.

## Frozen source and executable identity

Product source is frozen at `acb4ed6e609aaabef76e1df85aad67192ef3a8d6`.
The final test set is frozen at `59e1e774d0f0891c3fcb88de57ac62c30f18484d`.
Later commits contain evidence/report updates. The product-source file hash is
`7d8a6a0d4a656fc9054d7cf2c3cedfa98ecf759e1eb9f36b15095ef61c07080f`.

The fixed executable used by the passing focused checks, completed full
suite, and final functional follow-up has SHA-256:

```text
26d57bc9fcc3a4c65b4d4a826c741ba8c7086b95d38f093069a2840670c0e143
```

The freshly rebuilt unmodified original-baseline executable has SHA-256:

```text
40212e7642b09c99a71965051cc9dfef2677541503f3ea87221a7d926dd98b98
```

That baseline hash equals the original failing-first compiler hash. The
fixed compiler was restored by a file move to its normal path. Its original
inode and SHA-256 were verified, along with the restored version header and
unchanged final product/test trees. No executable copy or redundant compiler
build was needed. See
[restored fixed identity](evidence/R7/oct28-restored-fixed-provenance.json),
[initial baseline identity](evidence/R7/baseline-provenance.json),
[build configuration](evidence/R7/CMakeCache.txt), and
[final validation](evidence/R7/oct28-final-validation.json).
No owned build/test process or queued command remains.

## Per-path cost and measurement handoff

For ordinary valued breaks, `CheckBreak` adds one boolean reachability test
after its existing value check. This is constant work independent of data
size. There is no added explicit heap allocation, metadata copy, scan, or
recomputation. Reachable breaks retain the existing value/provenance copies,
branch joins, and flow snapshots. A break value that leaves control flow
returns before those existing operations and list appends. No measured cost
or allocation reduction is claimed.

The mixing check now follows value checking. A valued break after a previous
bare break must evaluate its value through the checker before deciding if
the mix rule applies. The old checker rejected that path before examining
the value. This necessary existing `CheckValue` traversal can scale with the
expression and use the checker's existing allocations. It runs once, because
a return inside the value must not be treated as a valued exit. The fix adds
no second traversal or new data structure. Both accepted returning values
and rejected ordinary values are tested in both orders.

`NoteBreak` moves its existing reachability test before a scope access and
flag write. `CheckBreak` is its only caller. Bare breaks in while/for/block
constructs retain their existing flow-state capture/join behavior. There is
no new synchronization or platform-specific interface.

Shared consumers are `CheckLoopPasses`, `CheckLoop`, and `CheckEarlyBlock`
(loop/block flow and exit joins), `RetypeBranches` (numeric break-value type
changes), and `BuiltWhereReceived` (result placement). Their algorithms and
per-record operations are unchanged. They now receive records only for
breaks that can occur. No new work that scales with the number of records is
added. Existing data-dependent checking/joins remain. There is no runtime,
ABI, or code-generation source change. No other-platform execution, memory,
code-size, runtime, or compiler-time gain is claimed.

READY TO MEASURE. This is a handoff only; no R7 performance measurement was
performed. The coordinator retains lease authority. Compare against original
baseline `3ef85aa33971632971c80665f4b3dca7d4131dbc` when measurement is separately
authorized. Proposed workloads are ordinary valued loop/block breaks, scalar
and resizable-value joins, bare while/for/block breaks, and a large accepted
typechecking workload such as `goose_in_goose`. A return-valued break with a
valid fallback return permits the same program to compile on both revisions
and exercises the new early-exit path. Use accepted controls for cost
comparisons; the R7-only rejected baseline cases are correctness probes.
Measure end-to-end time and memory and park a clear loss. This worker ends
after the handoff and does not wait for or perform those measurements.
