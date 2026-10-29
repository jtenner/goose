# R10: pending-array argument inference

Branch: `fix/goose-r2-r10`.
Baseline: `67ad0726167292029f3dce9c28e370db48e625cc`, the current master when this work started. Master matched the requested revision. The fresh worktree was clean before the branch was created. Its initial HEAD was `3ef85aa33971632971c80665f4b3dca7d4131dbc`; no change from that old HEAD was carried onto this branch.

Only R10 is in scope. The full manifest at `aeef7d0f:docs/goose-r2-verification-wave.md`, R10 report at `76233242c4513cb43a3c9bd141c05b1de00f7755:docs/r2-verification/R10.md`, and retained R10 result and source records were read with `git show`. Their exact commands, stdout, stderr, and statuses are in [retained-inputs.json](evidence/R10/retained-inputs.json). No sibling fix or evidence branch was merged.

## Failing-first proof

Product source matched the baseline during the build and reproduction. [baseline-source.json](evidence/R10/baseline-source.json) records the source comparison. [baseline-provenance.json](evidence/R10/baseline-provenance.json) records all compiler source hashes, compiler and configuration hashes, and compile commands. The baseline compiler SHA-256 is `f2a81c7813c33a4ffcaf05652523dc4b9c7e9c304eb918aa8e8db237ec4dc679`.

The original fixtures are in the normal `test/typing/` layout. Their source bytes match the retained R10 fixtures. Each declares an uninitialized `let x: i64` and assigns it once inside the argument block. The pending receiver must learn its element type from that value. Both pending fixtures must print `[1]2\n` and exit 0. The typed controls differ only in the receiver annotation.

The exact focused command was:

```sh
mise exec clang@23.1.3 -- python3 docs/r2-fixes/evidence/R10/check_cases.py --label baseline-valid --baseline
```

The wrapper and child command both exited 0 because the baseline mode asserts the expected defects and passing controls. It does not assert that the bug is fixed. [baseline-valid-cases.json](evidence/R10/baseline-valid-cases.json) records every child command, working directory, source, source hash, stdout, stderr, status, and assertion result. [baseline-focused-valid.json](evidence/R10/baseline-focused-valid.json) records the wrapper command.

| Fixture | Each of `-O0` and `-O2` | Specific reason |
| --- | --- | --- |
| `pending_push_recheck` | Exit 1, empty stdout | `cannot assign to let x` at the one assignment |
| `pending_append_recheck` | Exit 1, empty stdout | `cannot assign to let x` at the one assignment |
| `pending_pool_index_recheck` | Exit 1, empty stdout | `cannot assign to let x` in `alloc_index` |
| `pending_pool_ref_recheck` | Exit 1, empty stdout | `cannot assign to let x` in `alloc_ref` |
| `pending_array_argument_effects` | Exit 1, empty stdout | `cannot assign to let a` in the first appended literal element |
| `typed_push_control`, `typed_append_control` | Exit 0 | Exact `[1]2\n` output |
| `pending_pool_elements`, `literal_array_arguments`, `empty_array_slice_args` | Exit 0 | Exact existing golden output |
| `pending_push_double_assignment`, `pending_append_double_assignment` | Exit 1 | Real duplicate assignment: `cannot assign to let x` |
| `pending_argument_unassigned` | Exit 1 | `variable x may be used before it is assigned` |

All 26 runs matched their baseline assertions. Thus there were 10 expected defect runs, 10 accepted control runs, and 6 expected rejection runs. The baseline proof and tests were committed before the product fix, in `311188fe`.

The initial added coverage had two fixture errors: a C-style dereference operator, which Goose does not use, and an unsupported implicit copy from a receiver block. Those results remain in `baseline-focused.*` and `baseline-cases.json`. The invalid receiver fixture was removed. The pool fixtures were split and corrected before the valid baseline proof. The fixed compiler then exposed an invalid optional-literal binding later in the combined fixture. That fixture was corrected to bind an optional to local storage and use `.= null` for the rebind. The final corrected fixtures were run again on the retained baseline compiler; all 26 baseline assertions still matched. See `baseline-final-fixtures.*` and `baseline-final-cases.json`. The initial optional failures remain in `fixed-focused.*`, `fixed-focused-valid.*`, and their case records. These were test setup errors, not compiler findings.

## Fix and scope

Only `src/typecheck_builtins.h` changes in product source. Before checking a pending receiver's element or sequence argument for its type, the checker saves the current flow state. This point is after the receiver check. It restores definite assignment, narrowing, reachability, and holder kills before the final argument check. The inference pass discards its provisional growth-log entries. Its cast verdicts stay in place: they record where an explicit cast is needed to determine the pending element type. The existing warning handling is unchanged. The inferred element type is retained.

The final signature check still uses the receiver as the construction destination and still performs the copy, type, reference, and growth checks. It applies the argument's flow effects once to the state that follows the receiver. Receiver and argument order stay the same.

The shared `e` signature covers `push`, `alloc_index`, and `alloc_ref`; `a` covers `append`. Regressions exercise all four. The append coverage includes both a block returning an array and a direct array literal whose elements assign different variables in order. It also checks the final assignment and narrowing state and retains a typed append control. The negative fixtures keep real duplicate assignments and reads before assignment as errors.

No shared interface, platform implementation, runtime, or code generator changes. No wider fix was required.

## Build and validation

Clang 23.1.3 was selected through process-scoped `mise exec clang@23.1.3`. Both C and C++ compiler versions and tool paths are in [tool-resolution.stdout](evidence/R10/tool-resolution.stdout). CMake used the installed `clang++-23` driver, the host system root, and host GCC 14 C++ libraries. Release flags were `-O1 -DNDEBUG -g0` for both languages. One build directory and one build job were used. `build` is a local link to `build-r2-r10`, so the normal suite's generated files use the same directory. No global tool settings changed.

Initial configuration selected system Clang 19 for C++. The first repair used a nonexistent unversioned C++ driver path. The versioned driver then lacked bundled C++ link libraries. A host system-root repair for C++ alone left CMake with C library paths from the bundled system root and failed at the final link. Setting the host system root for both C and C++ resolved these setup failures. All failed commands and streams remain in the `configure*` and `baseline-build.*` records. The successful configuration is `configure-native.*`; the successful baseline build is `baseline-build-native.*`.

Normal build command, with `CMAKE_BUILD_PARALLEL_LEVEL=1`:

```sh
mise exec clang@23.1.3 -- cmake --build build-r2-r10 -j 1
```

The first fixed build passed the 26 focused runtime checks, but the first full suite exited 1: 5,094 checks passed and four failed. The exact run is `full-suite.*`. Its failing names were:

- `expected-warnings appended_literals.goose`
- `benchmark declarations`
- `benchmark runtime`
- `benchmark checksums`

The three benchmark-script failures reported `shared-native benchmark lock unavailable or occupied`. The baseline's same three functional scripts then passed under the suite environment. They were contention failures, not confirmed baseline code defects. No lock was removed or bypassed. These were normal suite functional scripts, not additional performance measurements.

The baseline's exact `Runner.check_warnings` call for `appended_literals.goose` also passed. The first candidate had introduced a false redundant-cast warning at `pending.push(72 as u8)`. Holding and discarding the inference pass's warnings also discarded the cast verdict that says the cast is needed to determine the pending element type. The final fix removes that warning hold and keeps the original warning and cast-verdict handling. The existing normal-layout fixture provides the regression: it failed on the first candidate and passed on the original baseline. The focused checker now also checks its output and absence of warnings at both optimization levels. No expected-warning marker was added to hide the regression.

`baseline-suite-failures.*` records the first baseline comparison's summary. A filename collision in that evidence wrapper overwrote its detailed child record. The wrapper was corrected to use a distinct filename and the same checks were repeated. `baseline-suite-recheck.*` and `baseline-final-suite-checks.json` retain the complete final comparison. No compiler source or test input changed during that evidence repair.

The final focused checker runs 14 fixtures at both `-O0` and `-O2`, for 28 checks. It passes on the final compiler: 22 accepted runs match exact output, and six negative runs match their specific diagnostic. The baseline mode also matches all 28 assertions: 10 R10 defect runs, 12 accepted controls, and six negative controls. See `final-focused-complete.*`, `final-complete-cases.json`, `baseline-focused-complete.*`, and `baseline-complete-cases.json`.

During addition of the warning control, the focused harness first put that passing baseline control in its expected-defect list, then omitted it during repair. The final checker uses an explicit fixture list and baseline failure map and asserts the count of 28 records. The intermediate records remain under `baseline-28-*` and `final-focused.*`. No product change was made to address those harness errors.

The final compiler also passes the exact four targeted checks from the first full run. `final-suite-recheck.*` and `final-suite-checks.json` record their commands, streams, statuses, and warning assertion. The unmodified baseline also passes these four checks; no full-suite failure was classified as a pre-existing code defect.

The final full suite exited 0: **5098 checks passed, zero failures**. Exact command, with `CMAKE_BUILD_PARALLEL_LEVEL=1`:

```sh
mise exec clang@23.1.3 -- python3 test/run_tests.py --exe build-r2-r10/goose -j1
```

The run used the normal baseline profile: GCC 14.2.0 for the primary native C backend, TinyCC for JIT, and the process-scoped Clang 23.1.3 for Clang checks. Audio, gfx, physics, and ui packages were not built in. The normal suite reports 31 native-module fixture skips, 45 unsupported JIT fixture skips, two JIT sample skips, five native-module sample skips, and platform skips for huge pages and the Windows commit limit. The raw skip names are retained in `final-full-suite.stdout`. These are the suite's normal platform/backend limits, not R10 failures.

| Full-suite section | Passed |
| --- | ---: |
| lexer and shader compiler | 5 |
| parse, roundtrip and typecheck | 1324 |
| optimizer, stack report and C shapes | 14 |
| bounds-check annotations | 63 |
| generated C, built and run at -O0 and -O2 | 630 |
| dump-runtime programs | 13 |
| GS_DEBUG programs | 142 |
| compiler roots, runtime lifecycle and clang | 23 |
| builder return alignment | 1 |
| worker packet alignment | 1 |
| library headers | 1 |
| driver, diagnostics and language server | 57 |
| native example acceptance | 12 |
| native builds, packages and runtime I/O | 12 |
| goose_in_goose bootstrap | 23 |
| JIT (TinyCC) runs | 718 |
| parse errors (errors/) | 92 |
| typecheck errors (errors_tc/ and native modules' rejection tests) | 1891 |
| recovery (errors_tc/recovery/) | 17 |
| long call chains and guard runs | 6 |
| language reference examples (docs/reference.md) | 1 |
| samples | 52 |

The tested source is `70c29b0d5841882541e97e90cec59021f855c641`. The compiler SHA-256 is `61390070e4ec17509eafed79df64d0d16bf687a84a4a7fb37b32c80226ae2d2b`. `cast-fix-build.*`, `final-before-suite.json`, and `final-after-suite.json` record the build command, source and test hashes, compiler hash, configuration hashes, version header, and compile commands. Source hashes, test hashes, both compiler hashes, CMake cache and Ninja hashes, and the generated version header match before and after the suite. No source/binary mismatch remains. Final report and evidence commits change only documentation. Correctness execution covers Linux x86-64; no execution claim is made for other platforms.

`final-full-suite.*` retains complete stdout, stderr, status, and command data. `final-summary.json` records section counts and provenance comparisons. There are no remaining full-suite failures. The baseline's checks for all four names from the first failed run pass; none was labelled a pre-existing code defect. The known baseline R10 failures are the five fixtures listed in the failing-first table, each at both optimization levels.

## Cost and measurement handoff

The changed compiler path runs only when a pending array first learns its element type from `push`, `append`, `alloc_index`, or `alloc_ref`. Typed receivers, later operations on completed arrays, and the pending `format` path skip the new snapshot work. Generated runtime operations do not change for programs already accepted.

The two argument traversals already existed. The fix adds one `SaveFlow`/`RestoreFlow` pair. Its work and temporary storage grow with the named local flow entries, globals, narrowed globals, and active holder kills. `FlowState.locals` has inline capacity for 16 entries; larger snapshots can allocate. The narrowed-global and kill vectors can also allocate and copy. Named-frame collection walks lexical and function-value environments, searches its frame list, and sorts it; it has inline capacity for eight frames and can allocate beyond that. Its membership searches can add quadratic work in the named-frame count. Restoration also uses the existing checkpoint-aware variable writes for every saved local entry; deferred roots can record variable metadata copies through those writes. Truncating provisional growth entries can destroy their storage. Many first pending-array operations in one large scope can therefore add quadratic total snapshot work as the visible variable count grows. This is a measurement risk; the fix makes no performance claim. No new persistent cache, AST clone, or input-sized argument copy is added. No allocation-free claim is made.

No performance experiment or measurement lease was used. Only the suite's normal functional benchmark scripts ran. Their timing fields were not used for performance claims. No runtime or memory gain is claimed. The coordinator should measure the frozen fix against baseline `67ad0726167292029f3dce9c28e370db48e625cc` under the single global lease. All measurement inputs must be accepted on both revisions. Do not compare a baseline error with a successful fixed check. Blocks can use mutable-variable effects to keep both versions valid. Proposed workloads:

- Typecheck repeated first pending `push` and `append` calls with simple arguments and blocks, at 1, 16, 64, and many visible local variables.
- Include named outer variables, narrowed globals, and holder kills to exercise snapshot scaling.
- Include first `alloc_index` and `alloc_ref` calls and direct append literals.
- Use the same workloads with explicitly typed receivers as controls.
- Include whole-compiler representative typecheck workloads and peak memory/allocation checks; judge end-to-end cost, not only the inference helper.

A clear measured loss parks the fix. Measurement is required before landing.

## Handoff

The branch retains the R10 fix, seven positive fixtures with golden outputs, three rejection fixtures, the report, and raw evidence. The existing `appended_literals` fixture covers the cast-warning control. No other finding, PR, push, merge, upstream filing, independent review, extra agent, or worktree cleanup was used. The retained baseline compiler is in the one generated build directory so its identity can be checked against the baseline evidence. No generated output from another worker was changed.

READY TO MEASURE.
