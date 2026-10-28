# R6: Narrow the false while exit before the break join

R6 is fixed. The final normal full-suite attempt completed with **5030
passing checks and four shared-lock failure groups**, exit 1. All four
exact failures also occur on the unmodified original baseline. The focused
R6/flow checks pass **31/31**. No introduced failure was observed. The four
functional groups remain unavailable past their lock failure; a clean
full-suite result is not claimed. **READY TO MEASURE** is a handoff only.

Branch: `fix/goose-r2-r6`.
Original baseline: `3ef85aa33971632971c80665f4b3dca7d4131dbc`.
Current master: `67ad0726167292029f3dce9c28e370db48e625cc`.
The branch remains based on the original baseline. It was not rebased.
The product change is frozen in
`977ee9c21937e3ad68efe9b73e0a366df762580a`.

## Scope and required behavior

The supplied worktree was clean and matched the expected original master
before branch creation. I read the full manifest at
`aeef7d0f:docs/goose-r2-verification-wave.md` and the R6 report, checker,
results, source excerpts, and spec excerpt at
`437001b2f1a71684b6520046b7a6f489c1892bb8` with `git show`.

For optional `n`, `while !n { return 1; } return n;` must typecheck:
the body returns and the only loop exit proves non-null. Null equality
has the same rule. A reachable break can leave `n` null and must prevent
that narrowing unless the break state independently proves non-null.
These are valid, reachable inputs, covered by calls in each fixture's main.

The entire product fix is one call in `TypeCheck::CheckWhile`:
`NarrowCond(x->cond, false)` after `RestoreFlow(exit)` and before
`JoinBreakFlow(sc, true)`. This is the narrowest owning layer. It uses the
final settled condition state and joins independent break states after
narrowing. No shared helper, interface, platform branch, or other finding
was changed.

## Failing-first regression proof

Tests use the normal `test/typing`, `test/errors_tc`, and `test/expected`
layout. The same committed inputs were run before and after the fix.

| New fixture | Original baseline | Fixed compiler |
| --- | --- | --- |
| `optional_while_false_exit` | Exit 1 at `return n;`, expected `i64`, got `i64?` | Check passes; exact output passes at `-O0` and `-O2` |
| `optional_while_false_equality` | Same error for both equality orders | Check and both runs pass |
| `optional_while_false_join` | Same error for rebind/continue and narrowed-break functions; optional operands rejected in the disjunction function | Check and both runs pass |
| `optional_while_false_break` | Required optional-type rejection at `return n;` | Same required rejection |
| `optional_while_false_equality_break` | Required optional-type rejection at `return n;` | Same required rejection |

The positive fixtures cover negation, both null-equality orders, zero
iterations, returning bodies, rebind and continue back edges, a break
that proves non-null, and false disjunction. They contain equivalent `if`
and scalar controls. The focused area also covers existing while errors,
break flow, optional call effects, scope projection, and global optional
flow. The original verification report separately retains the equivalent
`if` control's passing baseline execution.

The baseline focused driver exits 1: **22 passed, 3 expected regression
failures**, across 15 fixtures. The fixed driver exits 0: **31 passed,
0 failed**. Eight positive fixtures each check and run at Goose `-O0` and
`-O2`; seven negative fixtures each require their exact diagnostic and
exit 1. See [baseline-focused.json](evidence/R6/baseline-focused.json),
[fixed-focused.json](evidence/R6/fixed-focused.json), and the per-command
stdout, stderr, and status files beside them.

## Build, environment, and frozen executable

The existing normal Debug build was configured and built with one job:

```sh
cmake -S . -B build-r6 -G Ninja -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS= -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_C_FLAGS_DEBUG='-O0 -g0'
cmake --build build-r6 -j 1
```

Configure, original baseline build, and fixed build each exit 0 with
empty stderr. The host is Linux x86-64, GCC 14.2.0, with Debug assertions
and no debug symbols or built-in native packages. The source-based
baseline compiler built by this worker had SHA-256
`f44b46d0d76f8a0814a3b6d44abf16740ec43282150bd23e05ad83e4e26dfd8a`.

The tested fixed executable is `build-r6/goose`, SHA-256
`95e6fc9a0e3bb6192ba1f4bc4d1f5d74ebd7693b99ff53a2d640572fcfded299`.
Its version header names `v2026.3-441-g977ee9c2`. Every tracked compiler,
CMake, and third-party source hash, plus executable, build rules, cache,
and version-header hashes, matches the passing focused run before and
after final execution. All eight new fixture/output files also match the
test checkpoint `37e84228`. Thus no repeated focused run or rebuild was
needed after documentation-only resumes. See
[fixed-before-provenance.json](evidence/R6/fixed-before-provenance.json),
[comparison-resume-before-provenance.json](evidence/R6/comparison-resume-before-provenance.json),
and [final-after-provenance.json](evidence/R6/final-after-provenance.json).
Later evidence-only commits do not change the tested product source.

Clang 23.1.3 is installed. Process-scoped `mise exec clang@23.1.3` resolves
`/home/dev/.local/share/mise/installs/clang/23.1.3/.mise-bins/clang`;
`clang --version` exits 0. `gcc` resolves to `/usr/bin/gcc`.
`CMAKE_BUILD_PARALLEL_LEVEL=1` is verified. No global setting changed.
See [final-tool-resolution.stdout](evidence/R6/final-tool-resolution.stdout).

There is one worker compiler build directory. Final validation reused it
and the existing executable. Disk had 30 GB free before the full suite;
no cleanup or extra executable copy was needed. The normal test runner
also uses its existing generated-output directory `build/`.

## Completed normal full suite

From this worktree, the evidence driver saves exact command, cwd, stdout,
stderr, and exit status:

```sh
python3 docs/r2-fixes/evidence/R6/run.py full-suite-completed mise exec clang@23.1.3 -- env CMAKE_BUILD_PARALLEL_LEVEL=1 python3 -u test/run_tests.py --exe build-r6/goose -j 1
```

Result: **status 1, 5030 passed, 4 failed groups**. Top-level stderr is
empty; the runner prints child diagnostics into stdout. Full output and
section counts are in [full-suite-completed.stdout](evidence/R6/full-suite-completed.stdout)
and [full-suite-completed-summary.json](evidence/R6/full-suite-completed-summary.json).
This includes 1304 front-end checks, 620 native C checks at `-O0`/`-O2`,
708 JIT checks, 1875 expected typecheck-error checks, 23 bootstrap checks,
52 sample checks, and the other sections listed in the summary.

Exact remaining failures:

| Runner failure name | Same functional script on original baseline | Result |
| --- | --- | --- |
| `benchmark runtime` | `test/bench_runtime.py` | Exit 1; same shared-lock diagnostic |
| `benchmark checksums` | `test/bench_checksums.py` | Exit 1; same shared-lock diagnostic |
| `benchmark thermal` | `test/bench_thermal.py` | Exit 1; same shared-lock diagnostic |
| `benchmark compatibility` | `test/bench_compatibility.py` | Exit 1; same shared-lock diagnostic |

Each reports `shared-native benchmark lock unavailable or occupied`.
These are environment/lock limitations also observed on the original
baseline, not R6 product defects. No lock was bypassed, removed, or taken
over. Checks after each script's early failure remain unverified.

The suite normally skips 31 native-package fixtures and five native
samples without built-in layers, 45 unsupported JIT fixtures and two JIT
samples, huge-page checks where unavailable, and a Windows-only check.
See the raw skip lists. No GPU work or other-platform execution is claimed.

## Exact original-baseline comparison

The comparison uses **unmodified original product baseline
`3ef85aa33971632971c80665f4b3dca7d4131dbc`**, not current master.
The retained verification compiler at
`/home/dev/.t3/worktrees/goose/t3-8695da22/build-r2-verify/goose`
has SHA-256
`b6a1e77bc849e7233ee5244618babc3701b097efc0530bd6e4b91d7ee25ece99`.
It matches the immutable verification report at
`437001b2f1a71684b6520046b7a6f489c1892bb8` exactly and names baseline
version `v2026.3-439-g3ef85aa3`.

That verification worktree's report commit adds evidence/tests; its
product and stdlib bytes have an empty diff against the original baseline.
Its CMake compiler, mode, flags, package, and version settings match this
worker's original configuration. The four script inputs and C++ driver
inputs also have an empty diff against the original baseline. These checks
are retained in [original-baseline-config.json](evidence/R6/original-baseline-config.json)
and [original-baseline-functional-inputs.json](evidence/R6/original-baseline-functional-inputs.json).
No new baseline build, checkout, source switch, or executable copy was needed.

For each of the four scripts above, the exact captured command uses:

```sh
mise exec clang@23.1.3 -- env CMAKE_BUILD_PARALLEL_LEVEL=1 GOOSE_HOME=/home/dev/.t3/worktrees/goose/t3-226e1e8d/build/goose-home GOOSE_GFX_HEADLESS=1 python3 /home/dev/.t3/worktrees/goose/t3-226e1e8d/test/SCRIPT.py /home/dev/.t3/worktrees/goose/t3-8695da22/build-r2-verify/goose
```

`SCRIPT` is the corresponding table entry without `.py`. This matches the
full runner's process environment and calls the same functional script.
All four exit 1 with the same lock diagnostic. See
[original-baseline-failure-summary.json](evidence/R6/original-baseline-failure-summary.json)
and the `original-baseline-bench_*.json`, `.stdout`, and `.stderr` files.
The baseline executable hash was verified again after these calls. A full
baseline suite was unnecessary once every remaining exact failure was
observed through its same functional test.

## Earlier setup errors and interrupted attempts

The initial completed suite used an unset Clang shim: **5012 passed,
22 failed groups**, status 1. Eighteen were setup failures, now corrected:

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

The other four were the lock groups listed above. Earlier raw logs remain
under `full-suite.*` and `full-suite-summary.json`. In the final run, the
compiler/runtime/Clang section passes 21 checks and native examples pass
12 checks, with no Clang failure. No setup error is labelled a code defect.

F18, F19, and comparison holds were obeyed. The two corrected-Clang suite
attempts interrupted by holds exit -15 (SIGTERM), with capture-driver
status 241; they are not passing-suite evidence. Their logs and process
cleanup records remain under `full-suite-clang.*`, `full-suite-final.*`,
`f19-*.json`, and `comparison-*.json`. The final attempt above completed;
full-suite execution is no longer deferred. Historical hold reports and
checkpoints remain in branch history.

## Per-path costs and measurement handoff

The only changed product path is `CheckWhile`, including its use during
ordinary compilation and editor type checks. One extra `NarrowCond` call
runs after that while's loop passes settle. It walks the relevant existing
condition nodes and existing `rightkills` lists. Work scales with the
number of visited condition nodes plus visited kill entries. It derives
the false-condition facts once here; it does not recheck expressions or
replay condition side effects. No extra loop pass or flow snapshot call
is added.

For each newly narrowed optional, the existing constructor allocates one
`TypeExpr`, one `TypeRef`, and a `detailserials` map entry. Its owning
`alltypes`/`typedetails` vectors and map buckets can also grow and copy
stored pointers as capacity changes. These types stay owned by the AST
until it is released. This storage is needed to represent the proven
plain reference through the existing type system. No cache or wider helper
change was added before measurement.

| Path | Added cost or limit |
| --- | --- |
| Scalar/bool comparison or a bare optional condition | One helper call; no new type where the false condition proves no non-null fact. |
| Negation, null equality, false disjunction | Relevant condition/kill-list walk and the type allocations above for new facts. |
| Reachable break joins | Existing snapshot/join count is unchanged. New facts can survive or be discarded; added global facts can grow existing snapshot containers and participate in existing global intersections. |
| Deferred editor checks | The same work. Existing `Writing` can insert a first-write checkpoint record and copy a `VarDef`, including its owned state, before mutation. |
| Other shared-helper callers | `NarrowCond`, `NarrowedRef`, `Writing`, `SaveFlow`, and `JoinBreakFlow` and their other call sites are unchanged. Their existing work can carry the added facts. |
| Generated program | The added call is compiler flow analysis; it inserts no runtime operation by itself. |

This is a source-based cost account, not an allocation, memory, code-size,
or timing measurement. The necessary new allocations and input-size work
require measurement before landing. No performance gain or neutral result
is claimed.

Proposed coordinator workloads: compile scalar while controls; compile
negated/null-equality optional conditions and compound false disjunctions;
include global optional facts, many break joins, and repeated deferred
editor checks. Use programs accepted by both revisions for comparisons.
The newly accepted regressions remain correctness cases. Compare compile
work, allocations/AST retention, compiler size, and end-to-end compile
results against the original baseline under the coordinator's authority.
A clear measured loss parks the fix.

**READY TO MEASURE.** Correctness execution and baseline classification are
complete within the stated lock/platform limits. The existing functional
scripts run by the suite and the four same-script baseline checks were the
only benchmark-driver executions; no extra benchmark workload, timing
comparison, measurement lease, GPU work, agent, Claude, PR, push, landing,
or upstream filing was used. No further work is queued by this worker.
