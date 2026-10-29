# R2: generic struct inference and assignment flow

Status: R2 correctness checks pass. The full suite completed with five lock
contention failures; each failed functional script passed on a fixed
compiler repeat. Performance measurement is pending. **READY TO MEASURE.**

Branch: `fix/goose-r2-r2`.
Baseline: `67ad0726167292029f3dce9c28e370db48e625cc`.
The worktree was clean before the branch was created from master. Master
matched the requested revision. No sibling fixes or verification branches
were merged. Only R2 is in scope.

## Failure before the fix

The full manifest was read with
`git show aeef7d0f:docs/goose-r2-verification-wave.md`.
The R2 report, reproduction JSON, source excerpts, and original fixtures were
read from `4c81d32ff54e16d692bd135267893df5b9c2d486` and
`63e20799735bd10f292c7d0f669d06c7eebd7a8a` with `git show`.
Only the two R2 fixture files were copied into this evidence directory.

A fresh compiler from the baseline rejected this valid input:

```goose
struct Box<T> { value: T }
fn main() {
    let x: i64;
    let b = Box { value: (block { x = 2; 1 }) };
    print(b.value, x);
}
```

A `let` without an initializer can receive one assignment (§4.4). The field
value infers `T = i64`. Expected status is 0 and stdout is `12\n`.
At both `-O0` and `-O2`, the baseline returned 1 with empty stdout and
`cannot assign to let x (§4.4)` at the field initializer. The explicit
`Box<i64>` control returned 0 and printed `12\n` at both levels.

Exact commands, stdout, stderr, statuses, fixture hashes, and assertions are
in [baseline-cases.json](evidence/R2/baseline-cases.json). The baseline
checker returned 1: 8 of 14 checks passed and 6 failed. Those six failures
are the original reproduction, the positive regression, and the exact
location check for the later-reassignment control, each at both levels.
The double-assignment and read-before-assignment negative controls passed.
The existing default-inference control also passed.

## Change

The product diff adds one `SaveFlow` before the existing inference loop
and one `RestoreFlow` after it, in `StructLit::Check` in
`src/typecheck_nodes.h`. It does not change any shared helper or interface.
Inference still sees effects between written fields in their written
order. The final `CheckInits` pass starts with the flow from before the
literal, and applies assignment effects once. Destination adaptation,
field defaults, field order checks, and generic type binding keep their
existing code paths.

The fix is at the generic struct literal entry point. Explicit generic
arguments, nongeneric structs, enum literals, array equality, and pending
array inference do not enter this added code.

Normal test fixtures:

- `test/typing/struct_infer_flow.goose`, with exact expected output in
  `test/expected/struct_infer_flow.out`: named and positional construction,
  a first field that assigns a value read by the next field, nested inferred
  literals, declared defaults, explicit type arguments, and a field value
  bound before construction.
- `test/errors_tc/struct_infer_flow_reassign.goose`: reject a real second
  assignment after construction. The focused checker also requires the
  diagnostic to show `x = 3;`, which the broken compiler does not reach.
- `test/errors_tc/struct_infer_flow_double.goose`: reject two assignments
  within one literal.
- `test/errors_tc/struct_infer_flow_uninit.goose`: reject a read in a field
  before the later field assigns the local.

The same focused checker passed all 14 checks with the fixed compiler.
See [fixed-cases.json](evidence/R2/fixed-cases.json). This includes exact
stdout and the specific negative diagnostics at both Goose optimization
levels. The baseline and fixed runs use the same fixture hashes.

Each of the five positive construction forms was also checked alone at
`-O0` and `-O2`. All ten checks failed without the fix, with empty stdout,
status 1, and `cannot assign to let`. The two checks of the combined
explicit-type and pre-bound-value controls passed. The fixed compiler
passed all 12 separate checks with exact stdout. See
[baseline-expanded-variants.json](evidence/R2/baseline-expanded-variants.json)
and [fixed-final-variants.json](evidence/R2/fixed-final-variants.json).
Thus the focused R2 checks total **26 passed, 0 failed** on the fix.

## Build and validation

All correctness execution uses process-scoped `mise exec clang@23.1.3`.
No global mise configuration changed. Clang resolves to the installed
23.1.3 package. CMake uses its full C and C++ driver paths, Debug with
`-O0 -g0`, no built-in packages, and one build job. The C++ driver in this
package is named `clang++-23`.

Initial setup failed because that driver was not on PATH, then because the
Conda sysroot could not link the system C++ libraries. The final setup uses
`--gcc-toolchain=/usr --sysroot=/` for both languages and a fresh CMake
cache in the same build directory. This is a local build setup repair.
The initial failures and their exact stderr and statuses remain in the
`configure*` and `build-baseline*` evidence logs. The successful baseline
and fixed builds both returned 0. The existing warning in
`src/toolchain.h:117` is unrelated to R2.

The full-suite command is:

```sh
mise exec clang@23.1.3 -- env CMAKE_BUILD_PARALLEL_LEVEL=1 \
  python3 test/run_tests.py --exe build-r2-fix/goose \
  --profile baseline --cc clang --require-clang -j1
```

The full suite returned **1**, with **5,069 passed checks and 5 failed
checks**. All sections except the driver section passed. Exact section
counts and failure names are in
[full-suite-summary.json](evidence/R2/full-suite-summary.json); raw output
and status are in `full-suite.stdout`, `full-suite.stderr`, and
`full-suite.json` under the evidence directory.

All five failures reported
`shared-native benchmark lock unavailable or occupied`:

| Full-suite failure name | Exact functional script | Baseline repeat |
| --- | --- | --- |
| benchmark declarations | `test/bench_declarations.py` | status 0, passed |
| benchmark runtime | `test/bench_runtime.py` | status 0, passed |
| benchmark checksums | `test/bench_checksums.py` | status 1, same lock error |
| benchmark thermal | `test/bench_thermal.py` | status 1, same lock error |
| benchmark compatibility | `test/bench_compatibility.py` | status 0, passed |

The repeat uses the same scripts as the full-suite test functions, with
the same mise environment, `CMAKE_BUILD_PARALLEL_LEVEL=1`, `GOOSE_HOME`,
and `GOOSE_GFX_HEADLESS`. No shared lock was removed, bypassed, or replaced.
No measurement lease was requested. These are contention failures, not
confirmed product defects. Declarations, runtime, and compatibility passed
on the baseline repeat, so they are not called pre-existing code defects.
Checksums and thermal reproduce the exact lock failure on baseline product
source. See
[baseline-expanded-suite-failures.json](evidence/R2/baseline-expanded-suite-failures.json).

On the fixed repeat, declarations (43 checks), runtime (38 checks),
checksums (6 cases), and thermal (11 scripted scenarios, 5 failure-evidence
scenarios, plus monitor checks) passed. Compatibility again returned 1
with the same lock error. A repeat of only compatibility then returned 0, with **17 checks passed**.
Its exact output is in `compatibility-fixed-retry.stdout`.
See [fixed-final-suite-failures.json](evidence/R2/fixed-final-suite-failures.json)
and [compatibility-fixed-retry.json](evidence/R2/compatibility-fixed-retry.json).

Every full-suite failure now has a passing repeat on the fixed executable.
There are **no remaining failed functional scripts**. The original full-suite
result remains status 1, with the five contention failures; it is not
reported as an all-pass full run. No product or test-harness change was
needed for those retries. No new product defect was found. The two lock
failures actually reproduced on baseline are named above; the other three
are reported only as observed contention, not as baseline code defects.

The complete baseline failures are: `original-repro`, `flow`, and
`reassign` (wrong diagnostic location), each at `-O0` and `-O2` in the
primary focused run; `named`, `positional`, `ordered`, `nested`, and
`default`, each at both levels in the separate positive checks; and
`benchmark checksums` plus `benchmark thermal` in the baseline functional
repeat. All raw commands and statuses are retained. The baseline negative
controls `double` and `uninit` pass by requiring status 1 and the correct
specific diagnostic. This distinguishes expected regression failures from
shared-lock contention.
No benchmark or extra timing workload was run. Normal functional scripts
started by the suite are part of correctness validation. Shared-native
locks remain enabled.

## Source and binary identity

[baseline-provenance.json](evidence/R2/baseline-provenance.json) and
[fixed-provenance.json](evidence/R2/fixed-provenance.json) record all tracked
product/build file hashes, build configuration hashes, the generated
version header, source revision, and product diff.

- Baseline executable SHA-256:
  `229aefc1a654c19f0f3059c590864be5f2c0e4f21af6157c1f3adb191ff5638d`.
- Tested fixed source commit:
  `20d329c436bc749ee3ffbf4a4082bd52df18d35e`.
- Fixed executable SHA-256:
  `09423ddd5bb8dce82f4d510c1b2f7542a54fa24516d17a607080d6bfa0f179dd`.

The executable and every tracked product/build file hash stayed equal
before, during, and after the full suite. For the additional baseline
checks, only the four-line product fix was restored to baseline content in
the same worktree. Every product hash then matched the original baseline;
`git diff` against baseline for all product/build paths was empty. See
[baseline-restoration.json](evidence/R2/baseline-restoration.json).
The baseline repeat was rebuilt normally. Its branch HEAD was still
`20d329c436bc749ee3ffbf4a4082bd52df18d35e`; its version header therefore
records that commit with `-dirty`. Its product source is the exact baseline,
and its binary SHA-256 is
`1ad370c1fe2b1b4eed472ffe1a7f6b3966fa11381be3af3e486a1cf5aa1de4dc`.
This repeat did not reuse a stale compiler.

After the baseline checks, the fix was restored and rebuilt normally. The
resulting product hashes, CMake cache hash, Ninja configuration hash,
version header, and executable hash exactly match the frozen full-suite
build. See [fixed-final-provenance.json](evidence/R2/fixed-final-provenance.json).
Later report/evidence commits do not change that tested product source.

## Performance paths and costs

The affected path is compiler type checking for an inferred generic struct
literal. Shared callers include direct construction, literals in arrays or
other struct fields, function arguments, generic specialization, and
repeated control-flow checks. `CheckInits`, `SaveFlow`, and `RestoreFlow`
are unchanged. No generated runtime operation is added.

Each inference pass now saves and restores the relevant assignment and
narrowing state, reachability, and current killed-holder paths. That copy
is needed because the final field check needs the concrete inferred field
types. Reusing raw checked values instead would also need to preserve the
existing destination conversions and storage/lifetime checks.

Added cost is one flow snapshot and restoration per inferred generic
struct check. It scans named frames and their visible locals, scans globals,
and copies current kill entries. It scales with the visible flow state,
not just the number of written fields. `FlowState::locals` has 16 inline
entries; `NamedFrames` has 8. Larger states can allocate. The globals and
kill vectors can allocate when nonempty; kill records can copy strings.
The inline snapshot also uses automatic storage while inference is active;
nested literal checks can keep several snapshots live. Frame lookup and
deduplication also have their existing depth-dependent costs. `RestoreFlow` can invoke the existing deferred-state write barrier.
No claim of zero allocation, lower memory use, or faster compilation is made.

READY TO MEASURE, with the original full-suite contention result retained
and all five affected scripts passing in subsequent fixed checks. Proposed comparisons against
the exact baseline, under the coordinator's single global lease:

1. Typecheck many valid inferred `Box`/`Pair` literals with pure scalar
   fields, beside explicit-argument controls, at small and large local counts.
2. Repeat with deep lexical/function-value environments, narrowed globals,
   and many killed-holder paths to exercise snapshot storage and scans.
3. Typecheck nested literals, literals passed through generic functions,
   and existing `struct_literal_default_inference`, `slice_destinations`,
   and representative application sources. Compare end-to-end compile time,
   peak memory, allocations, and compiler code size with the same build flags.
4. Keep the R2 assignment fixtures as correctness gates. Their baseline
   rejection is not a valid successful-compile timing comparison.

The worker used no measurement lease and ran no measurements. A clear
measured loss must park this change before landing.

## Final retention

The implementation and first failing evidence are retained in commit
`20d329c436bc749ee3ffbf4a4082bd52df18d35e`. The final report and all additional
raw evidence are retained in the later report commit on `fix/goose-r2-r2`.
The final handoff gives that commit's full SHA. The worktree is checked clean
after that commit. No agent, Claude model, reviewer, PR, push, master
landing, upstream report, or measurement was used. The only compiler build
directory is `build-r2-fix`; `build/` contains the normal suite's generated
outputs. No other worktree or artifact was deleted.
