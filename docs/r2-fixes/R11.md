# R11: Keep const through enum mode changes

Status: **READY TO MEASURE**. The Release build passed. The focused run passed
254/254 checks. The completed normal full suite returned 0 with 5,030 successful
check entries, no failures, and empty stderr. Measurement is a later handoff.
No performance measurement was performed by this worker.

## Scope and fixed source

Only R11 is fixed. `Frozen..`, where `Frozen = const E`, and generic `T..`,
where `T = const E`, must keep the const qualifier and reject payload writes.
The integer payloads are valid. Reference match binders reach the writes.
The rule is in `docs/goose_spec.md`, section 9.5.

The fix uses the narrow owning paths in `src/resolve.h` and `src/typecheck.h`.
Alias mode conversion combines the use-site and resolved target const flags.
Generic mode conversion combines the use-site and bound type flags on the
fresh enum node. This does not change alias-chain traversal for R12 or the
shared enum constructor.

The branch is `fix/goose-r2-r11`. Its original baseline is explicitly
`3ef85aa33971632971c80665f4b3dca7d4131dbc`. The starting worktree was clean.
Current master was observed at `67ad0726167292029f3dce9c28e370db48e625cc`
on resumption. The fix was not rebased. Any failure comparison is against the
unmodified original baseline, not current master.

This retry continued the cancelled worker's authorized checkpoint
`4f99f5bfb06cfd8723b57e28a599ae6527cbd7ed` in the supplied worktree
`/home/dev/.t3/worktrees/goose/t3-d5b65f16`. The complete checkpoint diff was
inspected. No further product change was needed. The old worktree remained
read only. Its needed untracked build logs are retained in
`evidence/R11/prior-worker/`. No second checkout was made.

Read with `git show` before implementation:

- Full manifest: `aeef7d0f:docs/goose-r2-verification-wave.md`.
- Retained report: `30ae787935d17d12504ce954d1f90fb922438d1c:docs/r2-verification/R11.md`.
- That report commit's R11 results, source excerpts, checker, and control fixtures.

## Failing-first evidence and regression coverage

The retained original-baseline compiler was built from product source that
matched `3ef85aa33971632971c80665f4b3dca7d4131dbc`. Its SHA-256 is
`cd5de0b80be9b84afd2341b0ed46da949745729861c68543471ba5daf585cc0e`.
`baseline-source.json`, `baseline-build.*`, and `baseline-focused-results.json`
retain its configuration, provenance, commands, stdout, stderr, and statuses.
The corrected baseline harness returned 1: 252/254 checks passed and exactly
two regression assertions failed for the intended reason.

| Same regression check | Original-baseline compiler status | Fixed compiler status |
| --- | --- | --- |
| `check test/errors_tc/const_enum_alias_mode.goose` | 0; accepted the prohibited write | 1; required const diagnostic |
| `check test/errors_tc/const_enum_generic_mode.goose` | 0; accepted the prohibited write | 1; required const diagnostic |

Both baseline checks printed `typechecked ok` and no error. The tests require
exit 1 and `cannot assign through this path (const, or a read-only instantiation, §9.5)`
in an error diagnostic, not in an echoed source comment. The retained R11
verification also ran the original valid reproductions: both printed `2`
after the prohibited payload write. Thus an unrelated rejection cannot stand
for regression coverage.

Six normal `test/errors_tc/const_enum_*.goose` fixtures cover the two defects
and four rejection controls:

- `const_enum_alias_mode.goose`: const resolved alias converted with `..`.
- `const_enum_generic_mode.goose`: const bound generic converted with `..`.
- `const_enum_alias_mode_written.goose`: use-site const on a plain alias.
- `const_enum_generic_mode_written.goose`: use-site const on a plain generic binding.
- `const_enum_alias_variable.goose`: an alias already in const variable mode.
- `const_enum_generic_variable.goose`: a bound type already in const variable mode.

`test/typing/const_enum_mode.goose` and its exact expected output cover scalar
assignment, direct and alias enum payload writes, plain generic bindings in
both modes, const reads, and const bindings already in variable mode.
The focused harness also checks the surrounding const, enum, and alias error
fixtures, type-alias roundtrips and runtime output at `-O0`/`-O2`, and const-type
roundtrips/typechecking. Native thread execution belongs to the full runner.
This covers both changed branches and their qualifier controls. The full
suite adds the shared compiler, editor, conditional, and type-checking tests.

The passing focused command was:

```sh
python3 docs/r2-fixes/evidence/R11/focused.py build-r2-r11/goose retry-focused-results
```

Status 0; 254 checks passed; no failures. `retry-focused-results.json` retains
every exact command, expected result, stdout, stderr, and compiler status.
The source, test, and binary hashes matched on each resume and after the full
run, so the passing focused checks were retained without repetition.

## Corrected setup errors and interrupted attempts

The initial baseline harness had 256 checks: 249 passed and seven failed.
Two were the expected R11 regression failures above. Five were setup errors:

| Exact fixture and operation | Status | Setup error and correction |
| --- | --- | --- |
| `const_enum_mode.goose`: `--roundtrip --check`, `run -O0`, `run -O2` | 1 for each | The first positive fixture tried to replace a variable-mode enum. Section 4.4 freezes it at construction. The invalid replacement was removed. |
| `const_types.goose`: `run -O0`, `run -O2` | 1 for each | TinyCC cannot run its thread-local storage. The focused harness retains front-end checks; the full suite supplies native execution. |

The exact diagnostics remain in `baseline-initial-focused-results.json`
and its raw logs. These five failures are not product defects. This retry
has no observed unset-Clang-shim failure to classify; all earlier raw logs
were preserved. The final process-scoped Clang resolution passed.

The F18, F19, and comparison holds interrupted three earlier full-suite
attempts. Each owned command tree was terminated with SIGTERM and status 143.
The raw `retry-full.*`, `resumed-full.*`, and `final-full.*` streams/statuses
and the corresponding hold records are retained. The runner had not flushed
section counts before those stops. They are incomplete attempts, not suite
failure verdicts. Owned child groups, temporary paths, and orphan capture/suite
processes were checked before each hold report. No heavy work restarted until
an explicit window-closed message.

## Completed build, full tests, and limits

The normal build used one directory, `build-r2-r11`, and one build job.
The ignored `build` symlink points to it for the normal runner's outputs.
No redundant executable copy, second build directory, or cleanup was needed.
Free disk was 30 GB before the completed run and 29 GB after it.
The Release configuration adds no debug symbols to the compiler.

```sh
cmake -S . -B build-r2-r11 -G Ninja -DCMAKE_BUILD_TYPE=Release -DGOOSE_BUILTIN_LIBS= -DGOOSE_VERSION=r2-r11-validation
cmake --build build-r2-r11 -j 1
```

Configure status 0; build status 0. `retry-configure.*` and `retry-build.*`
retain the full streams/statuses. GCC warnings outside the changed lines are
in build stdout. `retry-cmake-cache.txt` and `retry-build-commands.*` retain
all build flags. Compiler: GCC C++ 14.2.0, Release `-O3 -DNDEBUG`, Linux x86-64.

The final tool check used process-scoped `mise exec clang@23.1.3` and returned
0. `completed-tool-resolution.*` records actual paths and versions. Global
tool settings were unchanged. The full command was:

```sh
env CMAKE_BUILD_PARALLEL_LEVEL=1 mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build-r2-r11/goose -j 1
```

Status **0**, with `all tests passed`, **5,030 successful runner check entries**,
**0 failures**, and **0 stderr bytes**. These are the runner's section counts;
individual functional scripts can contain several assertions within an entry.

| Runner section | Successful entries | Failures |
| --- | ---: | ---: |
| lexer and shader compiler | 5 | 0 |
| parse, roundtrip and typecheck | 1300 | 0 |
| optimizer, stack report and C shapes | 13 | 0 |
| bounds-check annotations | 63 | 0 |
| generated C, built and run at -O0 and -O2 | 618 | 0 |
| dump-runtime programs | 12 | 0 |
| GS_DEBUG programs | 142 | 0 |
| compiler roots, runtime lifecycle and clang | 21 | 0 |
| builder return alignment | 1 | 0 |
| worker packet alignment | 1 | 0 |
| library headers | 1 | 0 |
| driver, diagnostics and language server | 57 | 0 |
| native example acceptance | 12 | 0 |
| native builds, packages and runtime I/O | 12 | 0 |
| goose_in_goose bootstrap | 23 | 0 |
| JIT (TinyCC) runs | 706 | 0 |
| parse errors (errors/) | 88 | 0 |
| typecheck errors (errors_tc/ and native modules' rejection tests) | 1879 | 0 |
| recovery (errors_tc/recovery/) | 17 | 0 |
| long call chains and guard runs | 6 | 0 |
| language reference examples (docs/reference.md) | 1 | 0 |
| samples | 52 | 0 |

`completed-full.json`, `completed-full.stdout`, and `completed-full.stderr`
retain the exact command, status, and raw streams. `completed-summary.json`
retains all section counts and exact skip lists. There are no remaining named
failures, no observed final setup or lock-contention failure, and no introduced
failure to classify. A new original-baseline failure check was not needed.
The two expected original-baseline regression failures remain proven above.

Normal limits: 31 audio/gfx/physics/ui tests were not run because their native
layers were absent. TinyCC skipped 45 unsupported test fixtures and two thread
samples. Five native-layer samples were skipped. Huge pages were unavailable;
the Windows commit-limit check was skipped on Linux. Exact names are in the
raw log and summary. No GPU execution or other-platform execution is claimed.
The existing functional scripts run by the normal suite are included; no
extra benchmark workload was run.

## Frozen source and executable identity

Product and test source match commit
`4f99f5bfb06cfd8723b57e28a599ae6527cbd7ed`; later changes are R11 report/evidence
only. The normal runner and toolchain scripts match the original baseline.
The final source tree IDs are:

| Path | Tree ID |
| --- | --- |
| `src` | `203e987efa4d7f908e5d60b7f40cd51e5513a042` |
| `cmake` | `28c8889fa27f13cdcb23013a446a02321d18de4d` |
| `third_party` | `5f5ace61fe65b250ebce54e7bb5e2faf4ff2fab4` |

Tested executable:
`/home/dev/.t3/worktrees/goose/t3-d5b65f16/build-r2-r11/goose`.
SHA-256: `3c2cc67b34147e6b2941ed16fc3c3f98835d215c4ef5bb02ef503ab1dd1b4a66`.
This is the same binary used for the passing focused run and completed full
suite. Its hash, all new test hashes, product source, and CMake cache were
checked after validation and still match. No rebuild was needed on resumption.
`retry-source.json`, `completion-start.json`, and `completed-provenance.json`
retain these checks and identities. The build version label is fixed at
`r2-r11-validation`.

## Per-path cost and measurement handoff

The alias variable-mode path adds one boolean OR and store. It uses the
existing enum detail allocation and existing argument-vector copy.
The generic mode-conversion path adds one boolean OR and store to the fresh
node already created by `EnumOf`. It adds no allocation or vector copy.
For an explicit `const T..` use, setting that flag on the fresh node also
avoids the outer `Subst` call to `ConstOf` and its extra node allocation/copy.
This is a source-level cost statement, not a measured gain.

Both paths already copy a generic argument vector, with work proportional to
the number of type arguments, to retain those arguments on the new mode's
detail. That existing cost is unchanged. The fix adds only constant flag work:
no new heap allocation, payload copy, tree walk, recursive substitution, or
recomputation. It does not modify shared bound types.

Shared callers include normal compilation, conditional activation, generic
function/type checking, and editor analysis through the same resolver and
substitution code. They receive the same branch-local cost. Non-enum generic
substitution, ordinary aliases, and the already-variable-mode generic return
have no added source-level work. Accepted programs gain no new runtime
operation; prohibited writes now stop during type checking.

**READY TO MEASURE.** The coordinator can compare the fix with the unmodified
original baseline `3ef85aa33971632971c80665f4b3dca7d4131dbc` in a later authorized
measurement window. Proposed workloads: repeated compiler checks and editor
analysis of enum-heavy code using plain/const aliases with `..`; generic
functions bound to plain/const enums with zero and several type arguments;
explicit `const T..` uses; and a general compiler-check control. Check
end-to-end compile cost, allocations, and peak memory. This is a handoff only.
