# R12: retain const through forward alias chains

Status: COMPLETE. Focused checks: **33 passed, 0 failed**. Final normal full
suite on 2026-10-28: **5,030 passed checks, 0 failures**, exit 0. The tested
compiler and frozen source are unchanged. READY TO MEASURE is a handoff
only; no performance measurement was done.

Original unmodified baseline: `3ef85aa33971632971c80665f4b3dca7d4131dbc`.
All baseline results below refer to this original revision, not current master.
Current master on resume is `67ad0726167292029f3dce9c28e370db48e625cc`.
The fix remains based on the original revision; no rebase was done.
The supplied worktree was clean, and HEAD and master matched this commit.
The worker created `fix/goose-r2-r12` directly from master in this worktree.
No other checkout, agent, PR, benchmark, or measurement lease is used.

Inputs read with `git show`:

- `aeef7d0f:docs/goose-r2-verification-wave.md` (full manifest).
- `75c13d787a0c3663c6b8871daf34e5e4975d63ac:docs/r2-verification/R12.md`.
- The same commit's R12 forward/reverse/direct fixtures, focused-results
  record, forward-run record, and specification excerpt.

The manifest requires qualifiers to accumulate over the full alias chain.
The source confirms the intermediate qualifier is skipped by the unresolved
alias traversal. The write is otherwise valid; only the const path must
cause rejection. Reverse declaration order and direct use of B are controls.

Tests use normal `test/errors_tc`, `test/typing`, and `test/expected` paths.
The forward, long-chain, and array cases are regressions. Reverse-order,
direct-alias, and use-site-const cases are rejection controls. The positive
fixture reads and replaces a const struct value, writes a mutable alias's
field, and replaces a const scalar. Existing alias, alias-cycle, const-struct,
and relative-const cases are included in the focused check.

Evidence is retained in `docs/r2-fixes/evidence/R12`. Each capture stores its
command, working directory, exit status, stdout, stderr, and compiler hash
when present. `capture.py` is the capture helper; `focused.py` checks the
exact diagnostics and output. The build has one directory, `build-r2-r12`:

```sh
cmake -S . -B build-r2-r12 -G Ninja -DCMAKE_BUILD_TYPE=Release -DGOOSE_BUILTIN_LIBS= -DCMAKE_CXX_FLAGS_RELEASE='-O2 -DNDEBUG' -DCMAKE_C_FLAGS_RELEASE='-O2 -DNDEBUG'
cmake --build build-r2-r12 -j1
```

No extra software was needed. Source/binary identity and command evidence
are retained below; the final section records the completed validation.

## Failure proof and implementation

Baseline build: exit 0. The compiler hash is
`aa3f5fec79b1c5c06d0e84cfd8dea5194b3189c67a0a94ce39c83ebb1a0f7900`.
`baseline_identity.json` records an empty product diff against master and the
master version header. Test/document changes do not affect product source.

Command:

```sh
python3 docs/r2-fixes/evidence/R12/focused.py baseline
```

Result: exit 1, **30 passed, 3 failed, 33 checks**. The only failures are
`alias_const_chain_array.goose`, `alias_const_chain_forward.goose`, and
`alias_const_chain_long.goose`. Each parses and typechecks with exit 0;
none emits the required const-write diagnostic. This proves each new
regression fails for the intended reason without the product fix. All
rejection and positive controls pass. Full subprocess output and status
are in `baseline_results.json` and `baseline_focused.*`.

`src/resolve.h` now collects the use-site and each target's `cq` in a local
Boolean during the existing alias traversal. The ordinary substitution
uses that result. This keeps both the final target qualifier and any
intermediate qualifier. It leaves source locations and shared type details
intact. The separate enum variable-mode conversion in R11 is outside this
fix's scope.

The baseline full suite started before the product edit and used the
unchanged, hash-recorded baseline executable until it exited. That
executable was rebuilt only after the baseline suite ended. Runtime
source, build configuration, fixtures, and harness source were unchanged.

## Cost analysis and measurement handoff

The changed path is compiler alias-name resolution, not generated program
execution. For a chain with N alias links, the existing N lookups and N
iterations remain. The qualifier OR now occurs at each link instead of
only at final substitution. A one-link ordinary substitution still needs
one OR; longer chains need up to N-1 more Boolean operations. The local
Boolean has constant storage. There are no new heap allocations, type or
container copies, lookups, recursive calls, or traversals. Non-alias and
conditional-skipped nodes exit before the changed code. The separate enum
variable-mode path also traverses this loop; its qualifier result remains
unused here, so its behavior is unchanged, with local Boolean work added.

Shared callers: normal post-parse resolution (`src/main.cpp`) and activated
conditional-body resolution (`ResolveConditionalBody` in `src/resolve.h`).
Both use the same loop. Activated bodies normally see resolved alias
targets; the added work is bounded by the links still unresolved. No
runtime, ABI, platform-specific, or build-tag interface changes occur.
The added Boolean work scales with the unresolved alias links already
visited. It is required to retain every intermediate qualifier. The
existing traversal complexity is unchanged. These are direct resolver
costs; correct qualifiers may select different existing typecheck or
specialization paths. No total compiler allocation or memory claim is made.

READY TO MEASURE. The coordinator should compare compiler
checks against the original baseline on (1) many short mutable and const alias uses,
(2) long forward chains with const at different links, (3) equivalent
reverse-order chains, and (4) repeated conditional-body activation using
aliases. Include a representative alias-light compile as a control. Use
valid read-only fixtures for timing, so early diagnostic exit cannot
create a false gain. Check end-to-end compiler cost and peak memory under
the global lease. No benchmark, workload timing, allocation measurement,
or code-size claim is made by this worker.

## Baseline full suite and setup repair

Command: `python3 test/run_tests.py --exe build-r2-r12/goose -j1`.
Result: exit 1, **5,009 passed checks and 21 failures** (sum of the runner's
section counts). The three R12 regression failures are the same accepted
writes as in the focused check. All other 18 failures are setup errors on
unmodified master: PATH selects the mise `clang` shim without an active
version. They are not evidence of compiler defects. The full suite's own
stderr file is empty; its stdout includes captured subprocess stderr.

The exact full-suite failure names are:

```text
compiler roots, runtime lifecycle and clang: FAIL native memory backend
compiler roots, runtime lifecycle and clang: FAIL cgen-clang-release codegen_exec.goose
compiler roots, runtime lifecycle and clang: FAIL cgen-clang-debug codegen_exec.goose
compiler roots, runtime lifecycle and clang: FAIL simd2-clang simd_versions.goose
compiler roots, runtime lifecycle and clang: FAIL simd1-clang simd_versions.goose
compiler roots, runtime lifecycle and clang: FAIL simd0-clang simd_versions.goose
compiler roots, runtime lifecycle and clang: FAIL simd2-clang stdlib_base64.goose
compiler roots, runtime lifecycle and clang: FAIL simd1-clang stdlib_base64.goose
compiler roots, runtime lifecycle and clang: FAIL simd0-clang stdlib_base64.goose
compiler roots, runtime lifecycle and clang: FAIL mul_add-simd2-clang-O2 simd_mul_add.goose
compiler roots, runtime lifecycle and clang: FAIL mul_add-simd1-clang-O2 simd_mul_add.goose
compiler roots, runtime lifecycle and clang: FAIL mul_add-simd0-clang-O2 simd_mul_add.goose
compiler roots, runtime lifecycle and clang: FAIL mul_add-simd2-clang-O0 simd_mul_add.goose
compiler roots, runtime lifecycle and clang: FAIL mul_add-simd1-clang-O0 simd_mul_add.goose
compiler roots, runtime lifecycle and clang: FAIL mul_add-simd0-clang-O0 simd_mul_add.goose
native example acceptance: FAIL jit_clobbers.py
native example acceptance: FAIL conditional_shared_layout.py
native example acceptance: FAIL native_config_definitions.py
typecheck errors (errors_tc/ and native modules' rejection tests): FAIL expected-tc-error alias_const_chain_array.goose (exit 0)
typecheck errors (errors_tc/ and native modules' rejection tests): FAIL expected-tc-error alias_const_chain_forward.goose (exit 0)
typecheck errors (errors_tc/ and native modules' rejection tests): FAIL expected-tc-error alias_const_chain_long.goose (exit 0)
```

The shared setup stderr is `mise ERROR No version is set for shim: clang`.
The native-example tracebacks also record the failed command, status 1,
and complete stderr. A direct `clang --version` returns status 1 with the
same stderr (`unset_clang.*`). `mise ls clang` shows Clang 23.1.3 installed.
`mise exec clang@23.1.3 -- clang --version` returns 0 and reports Clang
23.1.3 targeting x86_64-conda-linux-gnu (`clang_setup.*`). No installation,
global setting, credential, or product change was needed. Final validation
will use that explicit scoped environment. The original failures and
section counts remain in `baseline_full.*` and `baseline_full_summary.json`.
The baseline executable was not replaced until after this suite exited;
its SHA-256 still matched `baseline_identity.json` at completion.

The baseline build emitted two existing Release warnings, in
`src/codegen.h:1528` (unused variable `n`) and
`src/codegen_types.h:1239` (unused parameter `t`). Ninja puts their text in
`baseline_build.stdout`; `baseline_build.stderr` is empty. These are not
build errors.

## Fixed build and focused validation

Product source is frozen in commit
`831c6623a7b4ba1fb6b1e2959437c6f2e2b17cf2`. The normal incremental build in
the same directory, `cmake --build build-r2-r12 -j1`, exits 0. It emits only
the same two unused-symbol Release warnings recorded for baseline. Build
stderr is empty. There is one compiler build directory and no baseline
compiler copy. The normal test runner puts its generated test artifacts
under `build/`; that directory is not another compiler build.

Fixed compiler SHA-256:
`a942cf66147c8de88bf9b92ab05d256d443371439ddce4fd2a04ff605f4555da`.
Resolver SHA-256:
`efe863e896d8aa39f45684551c300d6dd0c2ebfa29c15f7dd3b32943af167ea8`.
The generated version header identifies `831c6623`. At the start of final
validation, HEAD is `898610a6de863385c9088e8096c94b1c653894c5`, which adds
only documentation/evidence. `fixed_identity_before.json` records empty
product/test diffs against both the product commit and HEAD. Thus the
version-header commit and current product source agree. Capture-helper
`compiler_sha256` fields are snapshots **before** each command; the build
capture therefore names its input executable. The post-build executable
is identified by `fixed_identity_before.json` and each fixed test record.

Command:

```sh
mise exec clang@23.1.3 -- python3 docs/r2-fixes/evidence/R12/focused.py fixed
```

Result: exit 0, **33 passed, 0 failed**. All three regressions now reject
only the prohibited write with the exact expected const diagnostic and
normal error status 1. Reverse-order, direct alias, use-site const,
alias-cycle, existing const-struct, relative-const, and positive controls
pass. The positive controls parse/roundtrip/typecheck and execute at Goose
`-O0` and `-O2`; stdout matches the expected files. The focused harness
retains every command, status, stdout, and stderr in `fixed_results.json`.
`fixed_focused.*` captures the aggregate result.

The fixed full suite uses:

```sh
mise exec clang@23.1.3 -- python3 test/run_tests.py --exe build-r2-r12/goose -j1
```

This run was terminated for the F18 global hold before completion. No source,
configuration, fixture, or executable changes were made while it ran.


## Historical record: F18 global hold

The user ordered a global build/test hold during the active fixed full
suite. The worker stopped the owned command tree, then sent SIGTERM to the
suite and its test compiler children. The capture wrapper recorded suite
status **-15 (SIGTERM)** and shell status **241**. This is an interrupted
validation command, not a compiler failure. No case or command is queued.

`fixed_full.{json,stdout,stderr}` preserves the partial run. Both partial
output files are empty because the runner had not flushed its buffered
summary. No completed full-suite count is claimed. The completed focused
result remains 33/33 passed. The baseline full-suite result remains 5,009
passed and 21 failures, classified above.

`f18_hold_stop.json` records the owned process tree and termination action.
`f18_hold_final.json` records process verification, partial-log sizes, and
the unchanged compiler hash. QUEUED BUILDS/TESTS: NONE. Full validation is
deferred until the user's explicit `F18 WINDOW CLOSED` message. No worker
will restart tests or builds without that message.

The fix is preserved in the worker branch. It is READY TO MEASURE as a
measurement handoff only; full-suite validation remains deferred. This
status grants no measurement or landing permission. Proposed workloads
and compiler-path costs remain in the handoff section above.


## Historical record: F18 resume and F19 global hold

The user sent `F18 WINDOW CLOSED` and authorized correctness validation to
resume. The clean retained branch was at
`df099ba4af6c8a49c03cec021570eb19d7d8182d`. Product and test source still
matched `831c6623a7b4ba1fb6b1e2959437c6f2e2b17cf2`; resolver and compiler
hashes matched the passing focused run. These checks are saved in
`resumed_identity_before.json`. No build or focused check was repeated.

The deferred full suite was started with this scoped command:

```sh
mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build-r2-r12/goose -j1
```

The user then ordered the F19 global hold while this long suite was active.
The worker stopped the owned process tree and terminated the suite and its
compiler children. `resumed_full.json` records **-15 (SIGTERM)**; the
capture wrapper returned **241**. The partial stdout contains the profile
line only; no completed section counts or named failures had been emitted.
Partial stderr is empty. This interruption is not a test failure or a
completed full-suite result. The completed focused result remains **33/33
passed**, and the unchanged-master results and corrected Clang setup
failure evidence remain retained above.

`f19_hold_stop.json` records the stopped process tree, and
`f19_hold_final.json` records the final process check, partial-log sizes,
and unchanged compiler hash. Remaining owned active build/test PIDs: NONE.
QUEUED BUILDS/TESTS: NONE. Full validation is deferred until the user's
explicit `F19 WINDOW CLOSED` message. No worker will resume on its own.
No measurement, lease use, benchmark workload, PR, upstream filing, or
landing occurred. The READY TO MEASURE handoff and proposed workloads
remain unchanged; full-suite correctness validation is still incomplete.


## Historical record: F19 resume and comparison heavy-work hold

The user sent `F19 WINDOW CLOSED` and authorized the deferred correctness
validation. The clean worker branch was at
`7b93c8c8a88dfdcb6c6a19a0d1423ab86ddae0bf`. Source, tests, resolver hash,
and compiler hash were unchanged from the 33/33 passing focused run.
`final_identity_before.json` records this verification. No rebuild or
focused checks were repeated.

The normal full suite was started again under scoped Clang 23.1.3:

```sh
mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build-r2-r12/goose -j1
```

The user then ordered the Starshine versus Binaryen comparison heavy-work
hold while the full suite was active. The worker stopped the complete
owned tree and terminated the suite and all its compiler children, also
covering children in other working directories. `comparison_hold_stop.json`
records the stopped tree. `final_full.json` records subprocess status
**-15 (SIGTERM)**; the capture wrapper returned **241**. The pending tool
wait received that completion. A redundant status read returned an unknown
session handle after closure; it was not a compiler or test failure.

`final_full.stdout` and `final_full.stderr` preserve the partial output.
No completed full-suite result is claimed. No new product failure or
master-failure classification is established from this interrupted run.
The completed focused evidence remains **33 passed, 0 failed**. The
baseline's 3 expected regression failures and 18 corrected unset-Clang
setup failures remain separately recorded above. No setup or lock problem
is labeled a compiler defect.

`comparison_hold_final.json` records partial log sizes, emitted section
counts and named failures (if any), the unchanged compiler hash, and the
final process inspection. All recorded descendants have ended. The check
also found no orphan owned compiler, suite, sample runner, document runner,
or capture process in this worktree. Active builds/tests/benchmarks: NONE.
Queued builds/tests/benchmarks: NONE. QUEUED HEAVY WORK: NONE.

Full-suite correctness validation remains deferred until the explicit
`COMPARISON WINDOW CLOSED` message. No heavy follow-up or worker is queued;
the worker will end the turn and will not resume on its own. No timing,
benchmark workload, measurement lease use/transfer, PR, upstream filing,
or landing occurred. READY TO MEASURE remains a handoff only; the static
per-path cost analysis and proposed workloads above are unchanged.


## Correctness resume on 2026-10-28

The user explicitly lifted the comparison hold. The retained branch was
clean at `3895d75383da056f1ceebcd5e28488b7f20272ec`. Source and tests matched
the frozen product commit `831c6623a7b4ba1fb6b1e2959437c6f2e2b17cf2`, and
the compiler/resolver hashes matched the passing 33/33 focused run.
`completion_identity_before.json` records the identities, original baseline,
current master, empty product/test diff, and decision to reuse focused
results. No build, focused rerun, rebase, or scope expansion was needed.
No old suite or owned compiler process was active
(`completion_process_before.json`). Free disk was 30 GB; the existing
compiler build was 16 MB and the regenerable test output tree was 364 MB.
No artifact or working copy was removed or copied.

Scoped setup was verified with `completion_tool_resolution.*`: Clang
23.1.3 resolves through the installed mise path, GCC is `/usr/bin/gcc`,
Python is `/usr/bin/python3`, and `CMAKE_BUILD_PARALLEL_LEVEL` is `1`.
The probe returned 0 with empty stderr. Global tool settings were not
changed. The normal full suite then used:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build-r2-r12/goose -j1
```

`completion_full.{json,stdout,stderr}` retains the command result and full
output. Final completion and section counts are recorded below.


## Final completed validation on 2026-10-28

The resumed full suite completed normally with **exit 0, 5,030 passed
checks, 0 failures across 22 sections**. Its stderr is empty and stdout
ends with `all tests passed`. Counts are the sum of the normal runner's
section counts; they are checks, not a count of distinct fixture files.
There is no remaining named failure to reproduce on the original baseline.
There is no deferred full-suite check. The historical hold records above
do not describe the final state.

Command, including the process-scoped tool and build-job settings:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build-r2-r12/goose -j1
```

The retained capture wrapper is
`docs/r2-fixes/evidence/R12/capture.py`, invoked with label
`completion_full` and the Python command above. `completion_full.json`
records command, cwd, compiler hash, and status;
`completion_full.stdout` and `.stderr` retain all output.
`completion_full_summary.json` records every section count, named failure
list (empty), and exact skip lines. No extra benchmark workload was run.

| Validation | Passed checks | Failed checks | Command status |
| --- | ---: | ---: | ---: |
| Original unmodified baseline, focused | 30 | 3 expected R12 failures | 1 |
| Fixed compiler, focused | 33 | 0 | 0 |
| Original unmodified baseline, full, before Clang setup repair | 5,009 | 3 expected R12 plus 18 setup failures | 1 |
| Fixed compiler, full, scoped Clang 23.1.3 | 5,030 | 0 | 0 |

The baseline is exactly
`3ef85aa33971632971c80665f4b3dca7d4131dbc`, including for the baseline
failure records. The new regression fixtures were run against its
unmodified product source. Current master
`67ad0726167292029f3dce9c28e370db48e625cc` was not used as a replacement
baseline and was not merged or rebased into this fix.

The three expected baseline failures remain the exact accepted-write cases
`alias_const_chain_array.goose`, `alias_const_chain_forward.goose`, and
`alias_const_chain_long.goose`. All three now pass the diagnostic checks in
the focused result and the normal typecheck-error suite. The 18 baseline
unset-Clang-shim setup failures are listed by exact name in the earlier
baseline section; all affected sections now pass: compiler roots/runtime/
Clang **21/21** and native example acceptance **12/12**. They were corrected
with process-scoped tool selection, without a product or global setting
change. No pre-existing product defect, introduced defect, or lock-contention
failure remains in this run. No shared-native lock was bypassed or removed.

The full suite's completed section counts are:

| Section | Passed checks | Failures |
| --- | ---: | ---: |
| lexer and shader compiler | 5 | 0 |
| parse, roundtrip and typecheck | 1,300 | 0 |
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
| typecheck errors (errors_tc/ and native modules' rejection tests) | 1,879 | 0 |
| recovery (errors_tc/recovery/) | 17 | 0 |
| long call chains and guard runs | 6 | 0 |
| language reference examples (docs/reference.md) | 1 | 0 |
| samples | 52 | 0 |

Normal suite limits are retained, not counted as extra validation:

- 31 audio/gfx/physics/ui runtime fixtures were skipped because their native
  layers were not built in; their applicable compiler checks still ran.
- 45 JIT tests were skipped for existing TinyCC limitations. Their normal
  native test paths ran where supported by the standard runner.
- The samples runner skipped 2 JIT samples and 5 native-layer/GPU samples.
- Huge-page and Windows commit-limit probes were skipped for host support.
- This is the Linux x86-64 baseline profile with GCC 14.2.0, scoped Clang
  23.1.3, and TinyCC. Other host platforms and the optional CMake LSP test
  target were not added to the requested normal suite. No GPU work ran.

The fixed normal compiler build had already passed before the holds. The
source, fixtures, harnesses, compiler executable, and resolver hash still
matched that frozen build and the 33/33 focused run, so neither the build
nor focused checks were repeated during this final resume.
`completion_identity_after.json` verifies empty product/test diffs against
both the frozen product commit and the checked-out branch. It also records
the exact original-baseline product patch, CMake configuration, and version
header. The compiler hash before and after the full suite is identical:

```text
product commit: 831c6623a7b4ba1fb6b1e2959437c6f2e2b17cf2
compiler SHA-256: a942cf66147c8de88bf9b92ab05d256d443371439ddce4fd2a04ff605f4555da
resolver SHA-256: efe863e896d8aa39f45684551c300d6dd0c2ebfa29c15f7dd3b32943af167ea8
version header: v2026.3-441-g831c6623
```

The final documentation commits add no product or test change, so this
version header correctly identifies the tested product source. All source,
tests, raw evidence, status records, and reports are retained on
`fix/goose-r2-r12`. There is one compiler build directory, no redundant
compiler copy, and no artifact cleanup was needed. No agent, Claude call,
PR, push, upstream filing, landing, measurement, or lease use occurred.

The owning layer remains the alias-substitution loop. The fix adds no new
caller or type-kind-specific path. Forward struct/array chains and the
longer chain prove the changed traversal behavior. Reverse-order,
direct-alias, use-site-const, mutable, whole-value replacement, scalar,
alias-cycle, and existing const controls protect the surrounding behavior.
The shared normal and conditional-body resolver callers retain their
existing traversal and storage; the direct per-link costs and downstream
limits are stated in the cost section above.

**READY TO MEASURE.** Proposed coordinator workloads are many short
mutable/const alias uses, long forward const chains, reverse-order controls,
repeated conditional-body activation with aliases, and an alias-light
compile control. Use valid read-only inputs on both original baseline and
fixed source. Compare compiler work and peak memory under an authorized
future lease. This worker performed no performance measurement and makes
no runtime, memory, allocation-total, or code-size gain claim. Correctness
validation and implementation handoff are complete; no work is queued.
