# Goose round 2 fix wave

All twelve findings are fixed and **READY TO MEASURE**. All twelve final worker reports were collected and accepted after commit, diff, test-evidence and provenance checks. No final worker item failed or remains pending. This is a correctness and measurement handoff, not a landing decision.

Report branch: `coordinate/goose-r2-fix-wave`. The final handoff gives its head commit. To resolve the report commit from this branch, use `git log -1 --format=%H -- docs/goose-r2-fix-wave.md`.

Manifest read before any worker launch: `aeef7d0f:docs/goose-r2-verification-wave.md`. Launch order was R5, R9, R11, R12, R7, R6, R3, R4, R1, R2, R10, R8. At most eight workers were active. Each worker owned one finding and one fix branch. No queue remains.

## Fix branches and verdicts

Baseline A is `3ef85aa33971632971c80665f4b3dca7d4131dbc`, the original master. Baseline B is `67ad0726167292029f3dce9c28e370db48e625cc`, current master when the last four workers started after the measurement holds. The first eight fixes retain baseline A. R1, R2, R10 and R8 start from B and each reproduced its finding there. The first eight branches were not rebased.

| Finding | Fix branch | Final head commit | Baseline | Verdict |
| --- | --- | --- | --- | --- |
| R5 | `fix/goose-r2-r5` | `3e7a2ba5c14559e2dc2cc0ca9d6f4ace2bc5400f` | A | fixed and READY TO MEASURE |
| R9 | `fix/goose-r2-r9` | `d2347a9070f2c9097bd7ca8b812e16778c140a48` | A | fixed and READY TO MEASURE |
| R11 | `fix/goose-r2-r11` | `b3565fb3b9594683df90ac0147a09e29fbdfe6d0` | A | fixed and READY TO MEASURE |
| R12 | `fix/goose-r2-r12` | `0be7c226df0b418b91a512103ddafead8e9fb558` | A | fixed and READY TO MEASURE |
| R7 | `fix/goose-r2-r7` | `4e1b9e5ea438d81a50893e567f0bf0259fb522fe` | A | fixed and READY TO MEASURE |
| R6 | `fix/goose-r2-r6` | `fc7ce065a9e1baca023bea6810b246f5e4b96b7d` | A | fixed and READY TO MEASURE |
| R3 | `fix/goose-r2-r3` | `4158ce65cb63efe8f57febfe6ecfa4ce022aa17b` | A | fixed and READY TO MEASURE |
| R4 | `fix/goose-r2-r4` | `636fd5445715827b6795b4414b1b8ab28487b72b` | A | fixed and READY TO MEASURE |
| R1 | `fix/goose-r2-r1` | `dd8c82c55e65706e5f3d54f0befc57a4dbd8a129` | B | fixed and READY TO MEASURE |
| R2 | `fix/goose-r2-r2` | `e63e314fd468962a054050c67462a61fc92628bd` | B | fixed and READY TO MEASURE |
| R10 | `fix/goose-r2-r10` | `db99287e9f09314e1c08a1c8fae39e0d747a6eed` | B | fixed and READY TO MEASURE |
| R8 | `fix/goose-r2-r8` | `276bfa4b6ea0e83b9bd9c916a25a8815f98f0673` | B | fixed and READY TO MEASURE |

Each head exists, is retained by its named branch, descends from its stated baseline, contains its report and intended diff, and has a clean primary worker worktree. Source/test diff whitespace checks pass. Captured raw logs and cache files are preserved byte for byte; their output whitespace is not rewritten. The orchestrator inspected every source diff and final report and checked final command/status/provenance records. It did not independently rerun the worker suites. No combined fix branch was built or tested.

## Test evidence

All workers made a normal compiler build and completed the normal `test/run_tests.py` attempt. Builds used one job and process-scoped Clang 23.1.3 where needed. Exact CMake flags, tool paths, commands, streams, statuses, source revisions, binary hashes and normal skip names are in each retained report. Counts are each runner or focused checker's reported entries; they are not one common test inventory and must not be added as distinct tests.

| Finding | Failing-first evidence on recorded baseline | Fixed focused/area checks | Completed full suite | Follow-up and remaining limit |
| --- | --- | --- | --- | --- |
| R5 | 32 JIT output mismatches; programs exit 0; all 48 native controls pass | 96 ABI execution checks passed | 5018 pass; 3 failed groups; exit 1 | Runtime/checksums lock failures reproduce on A. Fixed declarations stays lock-blocked although A passes 43 checks. |
| R9 | 8 programs exit 0 and fail exact output checks; includes cache case on baseline and pre-cache fix | 28 passed | 5040 pass; 4 failed groups; exit 1 | All four lock failures reproduce on A; corresponding success paths remain unverified. |
| R11 | 252 checks pass; 2 prohibited-write regression assertions fail | 254 passed | 5030 pass; 0 failed groups; exit 0 | All pass, with normal skips. |
| R12 | 30 checks pass; 3 const-write regression assertions fail | 33 passed | 5030 pass; 0 failed groups; exit 0 | All pass, with normal skips. |
| R7 | 8 regression cases fail for the required exit/join reasons; controls pass | 29 + 2 mixed-break controls; 1974 area passed | 5058 pass; 2 failed groups; exit 1 | Two lock failures do not recur on A/fix follow-up; both scripts pass (43/38 checks), and three later fixed scripts pass. |
| R6 | 22 checks pass; 3 positive fixtures fail with the optional-type diagnostic | 31 passed | 5030 pass; 4 failed groups; exit 1 | All four lock failures reproduce on A; checks after their early failures remain unverified. |
| R3 | 6 positive runs and 1 const-diagnostic assertion fail for R3; controls pass | 11; 206 area passed | 5038 pass; 1 failed groups; exit 1 | Declaration lock failure reproduces on A; expected declaration diagnostic remains unavailable in that run. |
| R4 | 29 required observations, including 3 exact regression failures | 29 passed | 5024 pass; 5 failed groups; exit 1 | All five lock failures reproduce on A; lock-dependent success paths remain unavailable in the fixed run. |
| R1 | Original reproduction and 4 positive fixtures fail with repeated-assignment diagnostic; controls pass | 48 on final restored compiler passed | 5089 pass; 1 failed groups; exit 1 | Declaration lock failure reproduces on B; fixed retry passes all 43 checks. |
| R2 | Primary checker: 8 pass/6 exact failures; expanded forms: 10 defect runs/2 passing controls | 26 passed | 5069 pass; 5 failed groups; exit 1 | All five fixed scripts pass in follow-up. B reproduces checksums/thermal; the other three baseline scripts pass. |
| R10 | 10 expected defect runs, 12 accepted controls, 6 exact rejection controls | 28 passed | 5098 pass; 0 failed groups; exit 0 | All pass, including repaired cast-warning regression; normal skips. |
| R8 | Reproduction: 2 defects/4 controls; final focused set: 14 pass/17 exact expected failures | 6 reproduction; 31 focused passed | 5100 pass; 0 failed groups; exit 0 | All pass, with normal skips. |

The R11, R12, R10 and R8 full suites have exit 0. Other suite attempts retain exit 1 from stated lock failures, even where targeted fixed follow-ups later pass. No interrupted suite is counted as completed validation. R5/R9 ABI and equality output failures on baseline are regression proof, not passing executions.

Normal execution limits include 31 optional native-layer/GPU fixtures, 45 TinyCC-unsupported fixtures, two JIT samples, five native-layer samples, unavailable huge-page checks and a Windows-only commit-limit check. Reports give exact names. Validation is Linux x86-64 unless stated otherwise. R5 also has successful host compile-only checks for ARM64 and x86-64 PE TinyCC targets; these are not native runtime measurements or execution on those targets. Unnamed mixed aggregate `va_arg` fetching is outside the R5 fix.

## Per-finding cost and measurement handoff

Every finding is **READY TO MEASURE**, with the test limits above. No performance comparison, calibration, allocation experiment or extra benchmark workload was performed for these fixes. Existing benchmark-driver functional fixtures ran as required correctness tests; their printed timing values are not performance evidence. The global lease was not used or transferred. A later coordinator must obtain the lease, compare against the stated baseline with matching build settings, and park a clear loss. A baseline diagnostic exit is not comparable successful work.

- **R5:** Classify each SysV eightbyte and commit GP/SSE bank allocation together. Shared pair-register selection, load/store/spill and type-size paths also change. Layout queries and traversal grow with fields, array elements, union members and nesting; the supported register aggregate is at most 16 bytes. No added heap allocation or copy pass. Measure scalar/homogeneous/mixed JIT compilation, arguments/returns, register limits, nested/array/bitfield/union layouts, callbacks, code size and memory.
- **R9:** Decode targets from each original field address and separate pool/self origins in equality cache keys. Structural equality replaces raw byte comparison for affected layouts. Runtime work grows with visited fields/elements/encoded widths. Compiler origin-key visits, strings and distinct cached helpers can allocate. No new runtime heap allocation or element buffer. Measure fixed/nested/variable composites, arrays/ranges, nulls/mismatches, mixed pool/self cache forms in both orders, many generic types, and scalar controls.
- **R11:** Constant qualifier OR/store work on existing alias/generic enum-mode nodes. No added heap allocation or vector copy; one explicit-const conversion can avoid an existing outer const-node copy. Measure enum-heavy compiler/editor checks, const/plain aliases, generic enum arguments and a general compiler control.
- **R12:** Accumulate qualifiers in the existing alias traversal. Boolean work grows with the unresolved links already visited; storage is constant, with no added lookup, traversal or heap allocation. Measure short/long forward chains, reverse declaration controls, conditional activation and alias-light compiler inputs.
- **R7:** One reachability test for ordinary valued breaks; unreachable values stop before existing exit/join records. The mixed-break check must follow one existing value check, so rejected mixed cases can now perform expression-sized checking and its existing allocations. No new container or second traversal. Measure ordinary valued/bare breaks, scalar/resizable joins, returning break values and large typechecking workloads.
- **R6:** One false-condition/kill-list walk after while analysis. New narrowing facts can allocate TypeExpr/TypeRef/map and AST tracking storage and participate in existing snapshots/joins/deferred-editor copies. Measure scalar/optional/compound loops, globals, break joins and editor checks, including memory and allocations.
- **R3:** One existing RefArg adaptation per untyped block argument. Variant size checks and resizable-field paths can be walked repeatedly. New references need AST/type/detail metadata; deferred rollback can copy variable metadata. No backing-array content copy. Measure scalar/fixed-array controls, field iteration/forwarding, nested paths, variant fields and normal compiler workloads.
- **R4:** Read the already-resolved block parameter kind in the existing gate. No added allocation, copy, resolution, traversal or new array-length work. Newly accepted joins use existing slice conversion. Measure concrete/generic block calls with scalar, untyped, fixed-array and explicit-slice controls.
- **R1:** Every ==/!= check, including scalar/optional/same-type controls, now saves flow. Snapshot work grows with visible locals, global/narrowing state, frame discovery and kill records; capacities can spill to heap. Adaptation restores flow and rechecks operands to retain storage safety. Measure many comparisons with few/many locals and globals, nested frames, kill state, and array/slice joins. This is a broad compiler-path cost despite the narrow correctness trigger.
- **R2:** One snapshot/restore per inferred generic struct check only. Scans/copies grow with visible locals, globals, frames and kill state and can allocate; nested literal snapshots can stay live. Measure named/positional/nested/default inferred literals, explicit-type controls, generic calls and large flow state.
- **R10:** Snapshot/restore only when pending push/append/alloc_index/alloc_ref first learns an element type. Existing two argument traversals remain. Visible-state copies can allocate; named-frame membership work and many first operations in a growing scope can cause quadratic total work. Provisional growth-log truncation can destroy storage. Measure first pending operations at 1/16/64/many locals, outer frames/globals/kills, pool allocation and direct append literals, with typed receivers as controls.
- **R8:** Constant signed/unsigned range tests in joins, breaks, numeric adaptation/equivalence and diagnostics. No added Val field, container, heap allocation, data copy or AST walk. Newly accepted named constants can reach existing dependency tracking. Measure common signed joins, comparable high/high u64 controls, nested match/break joins and numeric-heavy compiler inputs.

## Failures observed on unmodified baselines

These are environment/setup failures, not confirmed unrelated compiler defects. The exact shared-native diagnostic is `shared-native benchmark lock unavailable or occupied`. Locks were not forced, removed or bypassed. The table names every distinct lock-failure group actually seen on an unmodified baseline.

| Failure name | Baseline evidence |
| --- | --- |
| `benchmark declarations` | A: R3 and R4. B: R1. R5 baseline declarations passes and is not claimed as another reproduction. |
| `benchmark runtime` | A: R4, R5, R6 and R9. |
| `benchmark checksums` | A: R4, R5, R6 and R9. B: R2. |
| `benchmark thermal` | A: R4, R6 and R9. B: R2. |
| `benchmark compatibility` | A: R4, R6 and R9, plus an earlier R5 attempt. Final R5 compatibility passes. |

R7 baseline declarations/runtime pass, so its transient full-run failures are not called reproduced baseline failures. Its fixed follow-ups pass both scripts and the later checksums/thermal/report scripts. R2 baseline declarations/runtime/compatibility also pass; all five affected fixed scripts later pass. R10 baseline checks for its first candidate failures pass, and final R10 full validation passes.

R12 observed the following 18 unset-Clang-shim failures in its unmodified A full suite. The diagnostic was `mise ERROR No version is set for shim: clang`. Process-scoped Clang 23.1.3 corrected them. The exact names also occur in earlier fixed attempts; those earlier logs are retained.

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

Additional local baseline-build setup failures were repaired before valid builds. They are not product defects:

| Worker | Failed setup and correction |
| --- | --- |
| R1 | CMake could not find `-lstdc++`; a scoped C++ wrapper selected host headers/libraries. |
| R2 | C++ driver missing from PATH, then host/Conda C++ library/sysroot link failures; explicit installed driver and host toolchain/sysroot flags corrected the same build directory. |
| R8 | Initial Clang 19/23 driver mismatch was interrupted; cached settings caused missing headers and mixed host/Conda linking. Fresh explicit Clang 23 C/C++ settings with host toolchain/sysroot built successfully. |
| R10 | Wrong/nonexistent unversioned C++ driver, missing bundled C++ link libraries and mixed C/C++ sysroot link failures; explicit versioned drivers and a host root for both languages corrected them. |

Expected newly added baseline regression failures prove the twelve assigned findings. They are distinct from the unrelated setup/lock failures above. Fixture/harness errors are not regression proof. R10 found and corrected a false redundant-cast warning in an intermediate candidate using the existing `appended_literals.goose` test; final focused and full tests pass without changing expected-warning markers. All initial mistakes, their stderr/statuses, and corrected evidence remain in the worker reports.

## Evidence access and retention

Each worker head in the verdict table contains `docs/r2-fixes/RN.md` and `docs/r2-fixes/evidence/RN/`. These paths remain on the worker branches and are not copied into the report branch. For example:

```sh
git show 3e7a2ba5c14559e2dc2cc0ca9d6f4ace2bc5400f:docs/r2-fixes/R5.md
git show db99287e9f09314e1c08a1c8fae39e0d747a6eed:docs/r2-fixes/R10.md
```

Every accepted report states the frozen tested source, exact compiler identity, build configuration, fixture hashes, and any later evidence-only commits. Source/binary differences caused by generated version labels are explained rather than treated as code failures. No sole working copy was deleted. Required source/tests/reports/raw evidence are retained in inspected commits reachable from the named fix refs. No further worker validation or heavy command is queued by this wave.

## Worker failures, holds and scope

The first R11 and R9 assignments failed during implementation/validation because GPT-6.1-Sol was at capacity. Each was retired and relaunched once in a fresh isolated worktree with the same model and high reasoning. Existing checkpoints/evidence were retained, and only the replacement wrote the branch. Both replacement reports are accepted. No other worker failed or never started. No final item is failed.

All workers used GPT-6.1-Sol with high reasoning. No Claude model was used. F18, F19 and the Starshine/Binaryen comparison imposed heavy-work holds. Owned commands were completed or stopped, owner/queue/process state was checked, and QUIET ACK was sent only after clear checks. Work resumed only after explicit window closure. Those interrupted attempts do not supply completed-suite counts. No lease was requested, used, granted or transferred for this wave.

**Nothing was landed on master by this wave. Nothing was filed upstream. No PR or push was made.** The consolidated branch changes only this report. The independent fix branches still require a later authorized measurement and landing process.
