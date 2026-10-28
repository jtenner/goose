# R5: SysV mixed integer/SSE structs

R5 is fixed for the tested Linux x86-64 SysV fixed arguments and returns.
The final focused checks pass 96/96. The final normal suite completed with
5018 successful checks and three shared-native lock failures. It is not an
all-green suite. The exact failures and original-baseline comparisons are
below. READY TO MEASURE is a handoff with these stated limits.

The branch is `fix/goose-r2-r5`. Its original baseline is
`3ef85aa33971632971c80665f4b3dca7d4131dbc`. Master was later
`67ad0726167292029f3dce9c28e370db48e625cc`; those changes were not imported.
All baseline comparisons below use the unmodified ORIGINAL baseline, not
that later master. No rebase, PR, push, landing or upstream filing was done.

The supplied worktree was clean before the required branch was created.
The full manifest was read with
`git show aeef7d0f:docs/goose-r2-verification-wave.md`. The retained R5 report,
fixture, runner, results and raw commands were read from
`015b9ceb9520436fd24259e9108b51ff6a743038` with `git show`.
No other finding was changed. No agents or Claude were used.

The owning layer is TinyCC's SysV backend. The old classifier merged all
fields into one class. It could not represent an integer first eightbyte and
SSE second eightbyte, or the reverse order. The fix classifies fields at their
actual offsets and commits both register banks only when the whole argument
fits. Caller setup, callee prologues and returns use those classes. Unaligned
fields use memory.

A classifier-only edit would be incomplete. Its virtual ABI type flows through
shared register selection, loads, stores and spills. Two internal mixed pair
types preserve each word's class through those existing paths. The fix keeps
the existing pair storage and copy paths. Fixed mixed parameters of variadic
functions also need the same allocation check; a native callback covers that
path. Unnamed mixed `va_arg` fetching remains outside this fix. Its existing
single-bank/stack interface has no new mixed support, and none is claimed.

Baseline failure evidence and coverage:

- The retained case uses valid fields at offsets 0 and 8. Its scalar controls
  pass. Before the fix, argument checks print `1, 1, 0` instead of `1, 1, 1`,
  and returns print `true, false` instead of `true, true` at both levels.
  The programs exit 0; the checker exits 1. Native C controls pass.
- The worker first built unmodified original-baseline source in its supplied
  worktree, then ran the same checks before and after the product edit.
  Initial evidence and the later 88-check fixture are preserved.
- The final normal-layout fixture has 24 cases at Goose `-O0` and `-O2`, with
  JIT and independent native C execution: 96 execution checks. It covers both
  field orders, arguments, returns, nested fields, arrays, same-eightbyte
  merging, homogeneous records, scalar and false-result controls, unaligned
  fields, both bank limits, callbacks and fixed variadic parameters.
- The final coverage check added C-only bitfield and union callbacks because
  the classifier handles those layouts too. Both use an incoming float in an
  addition; the union also checks an integer above 32 bits. These test-only
  additions required new focused evidence and a final normal suite. Product
  source and the tested compiler stayed unchanged.
- On the original baseline, the final fixture has 32 expected JIT output
  failures, all with program status 0. All 48 native controls pass. The checker
  exits 1. The same final fixture passes 96/96 with the fix, checker status 0.
  No unrelated rejection or crash counts as regression evidence.

The 16 failing baseline cases, each at both levels, are `argument`, `reverse`,
`array`, `nested`, `return`, `reverse_return`, `array_return`, `sse_full`,
`gp_edge`, `sse_edge`, `callback`, `reverse_callback`, `callback_sse_full`,
`callback_variadic`, `callback_bitfield`, and `callback_union`.
See `evidence/R5/expanded-baseline-cases.json`, `expanded-fixed-cases.json`,
and their named focused stdout/stderr/status records. The C library and
callbacks share a type header and are compiled by separate C backends.

Build and frozen identity:

```sh
cmake -S . -B build-r5 -G Ninja -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS= -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_C_FLAGS_DEBUG='-O0 -g0'
cmake --build build-r5 -j 1
```

The normal build exited 0. One existing CMake build directory was used, with
one build job and no debug symbols. Its product source was frozen at
`0f801af559eaacfc393f5049e9e91133213ce628`. Product blobs remain identical.
Final test source was frozen at `dc0e25072470b6312a9e165b43d3e6faaf26c175`.
Later changes contain only this report and evidence.

- Fixed compiler SHA-256:
  `129d87ef2cd82d1bd297a27946b8c7d538d29222467cd195ca4f2ea8812a6b14`.
- TinyCC driver SHA-256:
  `fb1765a399c130a775231eb2db579053164453acfedb672ab3bf95380d9ebfed`.
- Original-baseline compiler SHA-256:
  `25756220fd1aa979266b220982f263d8170c5809ebba0647da7f5a601a11d7d1`.

The existing verified baseline compiler was used read-only from its retained
verification worktree. Its hash matches the immutable verification report,
its product diff against the ORIGINAL baseline is empty, and its Debug,
compiler, optimization and builtin-library settings match this worker's
settings. The build directory path differs. No extra build or compiler copy
was added. Commands used this worker's cwd and `GOOSE_HOME`.
See `closeout-baseline-availability.json`, `expanded-provenance.json`,
`final-provenance.json`, and `final-summary.json`.

Commands for final validation:

```sh
mise exec clang@23.1.3 -- env CMAKE_BUILD_PARALLEL_LEVEL=1 PYTHONPATH=scripts python3 test/extern_mixed_abi.py --exe build-r5/goose --base build-r5/r5-tests --records docs/r2-fixes/evidence/R5/expanded-fixed-cases.json
mise exec clang@23.1.3 -- env CMAKE_BUILD_PARALLEL_LEVEL=1 python3 -u test/run_tests.py --exe build-r5/goose -j 1
```

Clang resolves through its installed 23.1.3 mise wrapper. Tool resolution and
version output are saved in `closeout-toolchain.*`; no global setting changed.
The full runner sets `GOOSE_HOME` to this worktree's `build/goose-home` and
`GOOSE_GFX_HEADLESS=1`. Baseline focused calls used those same values,
process-scoped Clang and `CMAKE_BUILD_PARALLEL_LEVEL=1`.

The final full command exited 1 after completing all sections. Stdout, stderr,
status and executable hashes are saved in `expanded-full-suite.*`; stderr is
empty because child diagnostics are included in the runner's stdout. Counts
below are suite checks, not subprocess counts. The 96 focused executions are
reported separately.

| Suite section | Passed | Failed |
| --- | ---: | ---: |
| lexer and shader compiler | 5 | 0 |
| parse, roundtrip and typecheck | 1298 | 0 |
| optimizer, stack report and C shapes | 13 | 0 |
| bounds-check annotations | 63 | 0 |
| generated C, built and run at -O0 and -O2 | 617 | 0 |
| dump-runtime programs | 12 | 0 |
| GS_DEBUG programs | 142 | 0 |
| compiler roots, runtime lifecycle and clang | 21 | 0 |
| builder return alignment | 1 | 0 |
| worker packet alignment | 1 | 0 |
| library headers | 1 | 0 |
| driver, diagnostics and language server | 54 | 3 |
| native example acceptance | 12 | 0 |
| native builds, packages and runtime I/O | 13 | 0 |
| goose_in_goose bootstrap | 23 | 0 |
| JIT (TinyCC) runs | 705 | 0 |
| parse errors (errors/) | 88 | 0 |
| typecheck errors (errors_tc/ and native modules' rejection tests) | 1873 | 0 |
| recovery (errors_tc/recovery/) | 17 | 0 |
| long call chains and guard runs | 6 | 0 |
| language reference examples (docs/reference.md) | 1 | 0 |
| samples | 52 | 0 |
| Total | 5018 | 3 |

Exact remaining failures and original-baseline comparison:

| Named check | Final fixed result | Original-baseline observation | Classification |
| --- | --- | --- | --- |
| `benchmark declarations` / `test/bench_declarations.py` | Full suite fails; focused recheck status 1, same lock diagnostic. | Same function passes 43 checks, status 0, in both focused baseline calls. | Lock rejection on the fixed runs; NOT claimed as an observed baseline failure. This functional check remains unavailable on the fix. |
| `benchmark runtime` / `test/bench_runtime.py` | Status 1; lock rejected the expected successful child, child status 2. | Same function status 1 with the same lock diagnostic. | Observed lock contention on both revisions, not a product defect. |
| `benchmark checksums` / `test/bench_checksums.py` | Status 1 at the f32 NaN case, with lock rejection. | Same function status 1 with the same lock diagnostic. | Observed lock contention on both revisions, not a product defect. |

The exact diagnostic is `shared-native benchmark lock unavailable or occupied`.
No lock was bypassed, removed or changed. Baseline script bytes match their
original-baseline versions. The compatibility check failed on the earlier
completed suite and also hit the lock on the baseline; it passes in the final
full suite. The earlier full suite had 5017 successful checks and four lock
failures. No full baseline suite was needed. See `closeout-baseline-failures.json`,
`baseline-bench_*.stdout/.stderr`, `baseline-final-bench-declarations.*`, and
`fixed-final-bench-declarations.*`. No introduced compiler defect was shown
by these lock rejections; declarations is left with the explicit comparison
limit above, rather than a pre-existing-failure claim.

Other limits and setup records:

- ARM64 and x86-64 PE TinyCC variants passed host compile-only checks with
  `cc -fsyntax-only -w -Ibuild-r5/tcc -Ithird_party/tinycc -DONE_SOURCE=1`
  and their target defines. This is not native execution on those platforms.
- The final suite skips 31 native-module runs, 45 unsupported JIT fixtures,
  two JIT samples and five native-module samples. Huge-page and Windows
  commit-limit checks are skipped by host capability. Exact names are in
  `expanded-suite-summary.json`. The native packages were not built in;
  no GPU work was run.
- The first focused harness had a toolchain-map indexing error before any
  program ran. It was corrected; `baseline-focused.*` preserves it as setup
  evidence. Scoped Clang setup and the final clang section pass.
- Three earlier suite attempts were terminated on explicit F18, F19 and
  comparison holds, status -15. Their partial records remain. They are not
  counted as completed suites or code failures. Final normal validation is
  complete with the three stated lock limits; it is not deferred.

Costs and shared callers:

| File and path | Added work and storage | Shared callers |
| --- | --- | --- |
| `third_party/tinycc/tcc.h` | Two internal type constants; no runtime storage or allocation. | Internal x86-64 ABI values only. |
| `third_party/tinycc/x86_64-gen.c`: classification | Two stack enum values for an aggregate; byte-offset/alignment checks and traversal of array elements. Work is linear in the fields/elements examined within the supported 16-byte register aggregate. Scalars use the direct switch. No heap data or classification cache. | SysV call allocation, prologues, returns, and the existing variadic classifier. Unnamed mixed `va_arg` remains a stated limit. |
| `third_party/tinycc/x86_64-gen.c`: call setup | The existing passes and `onstack` allocation remain. A shared helper checks both banks atomically. Mixed values use one GP and one SSE load plus destination-register moves. Stack fallback retains the existing copy path. | Every SysV call, including scalar and homogeneous arguments, uses the bank helper. |
| `third_party/tinycc/x86_64-gen.c`: prologues | The shared bank helper and per-word register-kind checks replace the two homogeneous loops. Mixed values store two words. Existing local argument storage and the variadic register-save area keep their sizes. | Fixed functions and fixed parameters of variadic functions. |
| `third_party/tinycc/tccgen.c`: register helpers | Constant-time checks for the new internal types in first/second register selection. No new container or heap allocation. | Scalar and homogeneous values also pass through these helpers; non-x86 targets exclude the mixed register cases. |
| `third_party/tinycc/tccgen.c`: `type_size` | Two additional internal-type comparisons in the existing pair-size case; mixed pairs have size 16 and alignment 8. No allocation. | Scalar and homogeneous type-size queries can reach this case. |
| `third_party/tinycc/tccgen.c`: pair loads/stores/spills | Select each word's scalar load/store type. Existing pair storage remains two words. Mixed values use a 16-byte pair. No new copy or allocation pass. | All existing two-word ABI values share the helpers. |
| `third_party/tinycc/tccgen.c`: return use | The existing return temporary/pair path is used. Its existing padding/alignment copy can still be needed for a small padded return. | Calls that return aggregates and functions that return aggregates. |
| `test/extern_mixed_abi.py`, `test/extern_mixed_abi.c`, `test/extern_mixed_abi_types.h`, `test/run_tests.py` | Test-only library, fixtures and 96 execution checks in the supported full-suite configuration. | No production caller. |
| `third_party/tinycc/README.md`, `docs/r2-fixes/` | Documentation and raw command capture only. | No production caller. |

Classification work scales with the aggregate layout tree, including array
elements and overlapping union members. Each visited node queries size and
alignment; an array also queries element stride. These metadata queries run
again in the existing call-generator passes. They replace the old class-only
walk because eightbyte offsets and unaligned-field checks need that metadata. Extra fixed-size locals and recursive
stack use follow layout nesting. This work is needed to assign each physical
eightbyte correctly. The old passes are retained; no classification cache,
extra pass, new heap allocation or new copy pass was added. Actual compile
CPU, stack footprint, allocation totals and code-size deltas are unmeasured.

READY TO MEASURE. The coordinator should compare the fix with a matching
original-baseline control for scalar-heavy JIT compilation, homogeneous
aggregate calls, nested/array/bitfield/union layouts, mixed argument/return
calls, both register-exhaustion paths and native callbacks. Include an
end-to-end JIT case. Check generated-code size, compile cost, runtime cost and
memory. A clear loss parks the fix. No performance measurement for R5, extra
benchmark workload, measurement-lease use or lease transfer was performed.
Existing benchmark-driver functional scripts ran only as authorized correctness
checks. This is a handoff, not measurement or landing approval.
