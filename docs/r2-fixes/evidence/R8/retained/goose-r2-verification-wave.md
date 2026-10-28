# Goose round 2 verification wave

All twelve findings are **CONFIRMED** on master `3ef85aa33971632971c80665f4b3dca7d4131dbc`. None is REFUTED or ALREADY FIXED. Workers found no covering fix in the available local branches or remote-tracking refs. They did not fetch remote refs, so this does not claim a search of unpublished or newly created remote branches.

Report branch: `coordinate/goose-r2-verification`. The report commit and branch head are given in the final handoff. To resolve the commit from this branch, use `git log -1 --format=%H -- docs/goose-r2-verification-wave.md`.

The manifest was read before any worker started: `5739c77356f6cabba47bac3ded6086bf698494d1:docs/hunt-astra-goose-r2.md`. Local master and origin/master both named the baseline above. The orchestrator assigned one finding to each of twelve isolated worktree workers. All used GPT-6.1-Sol with high reasoning. At most eight workers were active. R1–R8 started first; R9, R10, R11, and R12 started as slots became free.

## Verdict table

| Finding | Verdict | Evidence |
| --- | --- | --- |
| R1 | CONFIRMED | [Source, case, output, controls, and retained commit](#r1) |
| R2 | CONFIRMED | [Source, case, output, controls, and retained commit](#r2) |
| R3 | CONFIRMED | [Source, case, output, controls, and retained commit](#r3) |
| R4 | CONFIRMED | [Source, case, output, controls, and retained commit](#r4) |
| R5 | CONFIRMED | [Source, case, output, controls, and retained commit](#r5) |
| R6 | CONFIRMED | [Source, case, output, controls, and retained commit](#r6) |
| R7 | CONFIRMED | [Source, case, output, controls, and retained commit](#r7) |
| R8 | CONFIRMED | [Source, case, output, controls, and retained commit](#r8) |
| R9 | CONFIRMED | [Source, case, output, controls, and retained commit](#r9) |
| R10 | CONFIRMED | [Source, case, output, controls, and retained commit](#r10) |
| R11 | CONFIRMED | [Source, case, output, controls, and retained commit](#r11) |
| R12 | CONFIRMED | [Source, case, output, controls, and retained commit](#r12) |

## Suggested fix order

R5 has the hunt report's high severity. R9 also gives wrong runtime results. R11 and R12 accept writes that const rules prohibit. The remaining order groups flow, call adaptation, and repeated-check work. This is a suggested implementation order, not a measured cost estimate. The three repeated-check entry points need separate regression cases.

| Order | Finding | One-line fix sketch |
| --- | --- | --- |
| 1 | R5 | Classify each SysV eightbyte separately for arguments and returns; retain scalar controls and add register-exhaustion cases. |
| 2 | R9 | Compare decoded reference targets from each original field address, handle null, and exclude relative references from bytewise equality; cover nested and shared composite callers. |
| 3 | R11 | Preserve both use-site and resolved qualifiers through alias enum-mode changes and generic enum substitution. |
| 4 | R12 | Accumulate qualifiers over the full alias chain, or resolve each alias before substitution; retain declaration-order controls. |
| 5 | R7 | After a break value leaves control flow, record neither an exit nor a break value for joins; cover loop, block, and suffix handling. |
| 6 | R6 | Apply false-condition narrowing before joining loop break states; retain the negative break control. |
| 7 | R3 | Apply normal untyped reference inference before validating block-call arguments; preserve fixed-value copy behavior. |
| 8 | R4 | Use the resolved block parameter type to decide whether array branch joins are allowed. |
| 9 | R1 | Apply operand flow effects once during array equality adaptation while preserving left-to-right checks. |
| 10 | R2 | Isolate inference flow effects or reuse checked initializers so each field effect is applied once in source order. |
| 11 | R10 | Infer pending-array element metadata without applying argument effects before final checking; preserve receiver and argument order. |
| 12 | R8 | Keep the full unsigned literal range in branch metadata or defer the join until the destination is known; do not reinterpret high unsigned values as negative. |

## Evidence method and limits

Each worker first checked master history and available unlanded branches, then built a fresh compiler from the exact baseline in its own worktree. All twelve CMake configurations and builds exited 0. The common build command was:

```sh
cmake -S . -B build-r2-verify -G Ninja -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS= -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_C_FLAGS_DEBUG='-O0 -g0'
cmake --build build-r2-verify -j 1
```

The host was Linux x86-64 with GCC 14.2.0. Workers saved build stderr, exit status, binary hashes, source checks, reproduction output, and focused controls. The retained compiler hashes are listed below. Different worker binary hashes do not imply different product source: each report records its own build configuration and source provenance. The workers checked source and binary identity before final validation. No product source changed.

The commands below run in the corresponding retained worker worktree, with its fixtures and evidence. Worker reports are at `docs/r2-verification/RN.md` in their named report commits. Each report commit contains its raw evidence checkpoint as an ancestor. For example:

```sh
git show 428df91d538821e38b58f9a2fa6aece15e4f597d:docs/r2-verification/R1.md
```

The immutable report commits give the complete commands, source, logs, branch-search results, and evidence paths. They are retained on the listed worker branches. The orchestrator read every report and checked commit retention and scope. It did not independently run the cases. R4's supplied commit held raw evidence; its next commit held the report. The orchestrator checked that relationship and records both below. There was no disputed behavior verdict.

Some first-run harnesses incorrectly required empty stderr from accepted programs. Goose writes normal progress messages there. Workers repaired those harnesses, repeated their focused cases, and retained the initial logs. These were harness errors, not additional compiler findings. The absent types_exprs README and corrected history-query errors are also recorded in the affected reports. No unrelated compiler or build failure prevented a verdict.

Focused harness exit conventions differ: some exit 0 when the defect and controls match their assertions; others exit 1 when compiler output differs from required behavior. The case outputs and process statuses below determine the verdicts.

No worker performed fixes, benchmarks, timing measurements, lease use, full test suites, or sibling-project checks. No performance-sensitive product path changed, so there is no implementation performance delta to measure. No runtime, memory, allocation, or code-size gain is claimed. Execution results cover only the named Linux x86-64 build and cases. R5 and R9 were exercised at both Goose optimization levels; other findings have the narrower checks stated in their reports.

## Finding evidence

### R1

Array equality checks a single assignment twice. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_exprs.h:1887; initial checks at src/typecheck_nodes.h:438–439`.
- Reproduction case: `test/bug_hunt_r2/types_exprs/equality_recheck.goose`.
- Reproduction command: `build-r2-verify/goose test/bug_hunt_r2/types_exprs/equality_recheck.goose -O0`.
- Required behavior: Accept the single assignment; print `false\n2\n`.
- Observed behavior: Exit 1, empty stdout, `cannot assign to let x (§4.4)`.
- Controls: The same-size array case prints `true\n2\n`; the bound-right-operand case prints `false\n2\n`. Both exit 0.
- Source trace: Array-to-slice adaptation checks the operands again after the first check has recorded the assignment.
- Worker branch: `t3/array-equality-recheck`.
- Report and full evidence commit: `428df91d538821e38b58f9a2fa6aece15e4f597d`, path `docs/r2-verification/R1.md`.
- Raw evidence checkpoint: `9c7ed50bc2ac3f0359867bd15a2590faf1896436`. Output records: `docs/r2-verification/evidence/R1/reproduction-summary.json; equality_recheck.stderr` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `675b4e6bb0cde8ee1997c00b0daf4f0baeaace730dcdadd7a126c64cf606dfdd`.

### R2

Inferred generic struct construction checks a field assignment twice. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_nodes.h:369 and :395; second field check at src/typecheck_exprs.h:3075`.
- Reproduction case: `test/bug_hunt_r2/types_exprs/struct_infer_recheck.goose`.
- Reproduction command: `build-r2-verify/goose test/bug_hunt_r2/types_exprs/struct_infer_recheck.goose -O0`.
- Required behavior: Infer `Box<i64>` and print `12\n`.
- Observed behavior: Exit 1, empty stdout, `cannot assign to let x (§4.4)`.
- Controls: Explicit `Box<i64>` and an inferred field value bound before construction both print `12\n` and exit 0.
- Source trace: The inference pass checks the initializer, then `CheckInits` checks it again with the changed assignment state.
- Worker branch: `t3/verify-inferred-struct-recheck`.
- Report and full evidence commit: `4c81d32ff54e16d692bd135267893df5b9c2d486`, path `docs/r2-verification/R2.md`.
- Raw evidence checkpoint: `63e20799735bd10f292c7d0f669d06c7eebd7a8a`. Output records: `docs/r2-verification/evidence/R2/reproduction.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `f345f042ece2dc092a664073f36fcd75dc729a4c815d4f31bb29722045f1e9e2`.

### R3

An untyped block parameter does not bind a non-fixed lvalue by reference. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_calls.h:3810 and :3826; named-call adaptation at :362`.
- Reproduction case: `test/r2_verification/R3/fixtures/block_untyped.goose`.
- Reproduction command: `build-r2-verify/goose test/r2_verification/R3/fixtures/block_untyped.goose -O0`.
- Required behavior: Bind the grow-only array lvalue by reference and print `3\n`.
- Observed behavior: Exit 1, empty stdout, `xs is not fixed-size and is not copied implicitly`.
- Controls: An explicit block reference parameter and a named function with an untyped parameter both print `3\n` and exit 0.
- Source trace: Block-call inference takes the natural value type without the reference adaptation used by named calls.
- Worker branch: `t3/verify-untyped-block-reference`.
- Report and full evidence commit: `796b88a5c2519def9437805ed2e38872a56c4c7e`, path `docs/r2-verification/R3.md`.
- Raw evidence checkpoint: `0e275d4d84d4b6b3471d2d9d6e77ddb26830976c`. Output records: `test/r2_verification/R3/results.json; logs/block_untyped.stderr` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `d3f7d160782eaef5bcdb5dd5f4e2952fa8640f97d2eaa389f39121ffac729951`.

### R4

A generic block parameter resolved to a slice still rejects joined arrays. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_calls.h:3815; resolved parameter type at :3806–3808`.
- Reproduction case: `test/r2_verification/R4/block_generic_slice.goose`.
- Reproduction command: `build-r2-verify/goose test/r2_verification/R4/block_generic_slice.goose -O0`.
- Required behavior: Use the resolved `i64[:]` destination to join arrays of length 2 and 3; print `2\n`.
- Observed behavior: Exit 1, empty stdout, `branches have mismatched types: i64[2] vs i64[3]`.
- Controls: A concrete slice annotation and explicit slice branches both print `2\n` and exit 0.
- Source trace: The array-join gate reads the original `T` annotation instead of the resolved slice type.
- Worker branch: `t3/generic-block-slice-arrays`.
- Report and full evidence commit: `2010ad53b7f903e5b872b9b3c7b6dd1787223963`, path `docs/r2-verification/R4.md`.
- Raw evidence checkpoint: `290f281080275c5735039bb9d192dd1c0917f8c3`. Output records: `test/r2_verification/R4/results.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `57821e18c938f120d6175fddb7c594af8817a89f6c5b0f85ed045cd257926ae3`.

### R5

TinyCC uses the wrong SysV ABI for mixed integer/float structs. Verdict: **CONFIRMED**.

- Compiler source: `third_party/tinycc/x86_64-gen.c:1101, :1129, :1133; return use at :1197`.
- Reproduction case: `test/r2_verification/R5/argument.goose and return.goose; shared C fixture test/bug_hunt_r2/tinycc/mixed_abi.c`.
- Reproduction command: `python3 test/r2_verification/R5/verify.py`.
- Required behavior: For `struct Mixed { x: i64, y: f64 }`, argument checks print `1, 1, 1` on separate lines and return checks print `true, true`.
- Observed behavior: At Goose `-O0` and `-O2`, arguments print `1, 1, 0` and returns print `true, false`. Each program exits 0; the output checker exits 1.
- Controls: Scalar integer and float checks pass. GCC compilation of the same generated C gives all expected results for both cases and both Goose levels. The trailing float has a distinct value.
- Source trace: TinyCC combines all struct fields into one ABI class. This cannot express the integer/SSE register split required for the two eightbytes. Scope is Linux x86-64 SysV; register exhaustion and other layouts were not tested.
- Worker branch: `t3/tinycc-mixed-abi-verification`.
- Report and full evidence commit: `015b9ceb9520436fd24259e9108b51ff6a743038`, path `docs/r2-verification/R5.md`.
- Raw evidence checkpoint: `b9dcc76af56079575757e2435174655be83d157a`. Output records: `docs/r2-verification/evidence/R5/results.json; runs.json; mixed_abi.s` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `25756220fd1aa979266b220982f263d8170c5809ebba0647da7f5a601a11d7d1`.

### R6

A false while condition does not narrow the exit state. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_flow.h:1833; break-state join at :1834`.
- Reproduction case: `test/bug_hunt_r2/type_flow/while_false_exit.goose and while_false_equality.goose`.
- Reproduction command: `python3 test/r2_verification/R6/check_r6.py`.
- Required behavior: Accept `while !n { return 1; } return n;` for optional `n`: the only loop exit establishes non-null `n`.
- Observed behavior: Both while forms exit 1 with `expected a value of type i64, got i64?` at `return n;`.
- Controls: The equivalent `if` typechecks and prints `1\n`. A loop body with `break` is rejected with the expected optional-type diagnostic.
- Source trace: `CheckWhile` restores the state saved after the condition without applying false-condition narrowing before the break-state join.
- Worker branch: `t3/while-false-exit-state`.
- Report and full evidence commit: `437001b2f1a71684b6520046b7a6f489c1892bb8`, path `docs/r2-verification/R6.md`.
- Raw evidence checkpoint: `aaeac8ac10f738725653603401d0317a9c5a258d`. Output records: `docs/r2-verification/evidence/R6/results.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `b6a1e77bc849e7233ee5244618babc3701b097efc0530bd6e4b91d7ee25ece99`.

### R7

A break whose value already returned creates a false exit. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_flow.h:2137; consumers at :1729 and :1814`.
- Reproduction case: `test/r2_verification/R7/break_loop_return.goose; break_block_return.goose; break_unreachable_suffix.goose`.
- Reproduction command: `python3 test/r2_verification/R7/verify.py`.
- Required behavior: `loop { break { return 7; 3 }; };` returns 7. The block form also returns. An unreachable `unknown()` suffix is skipped.
- Observed behavior: Loop and block cases exit 1 with `function get can fall off the end without returning value(s)`. The suffix case exits 1 with `unknown function: unknown`.
- Controls: Direct loop return, direct block return, and direct-return suffix controls print `7\n` and exit 0. An unknown call after a reachable ordinary break is rejected as expected.
- Source trace: `NoteBreak` sets `hasbreak` before checking reachability. Enclosing constructs then restore a false exit path. Break-type join effects were inspected but not separately reproduced.
- Worker branch: `t3/r7-break-false-exit`.
- Report and full evidence commit: `87bc87cfdda9c68f9e03afc1c297f2c596310530`, path `docs/r2-verification/R7.md`.
- Raw evidence checkpoint: `8d2582e87f887f3d95fee90ea437677948e7e6a4`. Output records: `docs/r2-verification/evidence/R7/results.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `4993adbb944b8badfc266948a8c951420b78b7ae0c751a92cf9fb930e3180918`.

### R8

A large unsigned literal prevents a valid argument branch join. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_flow.h:1001; IntConsts at src/typecheck.h:2014`.
- Reproduction case: `test/r2_verification/R8/fixtures/u64_branch_argument.goose`.
- Reproduction command: `python3 test/r2_verification/R8/check.py --goose build-r2-verify/goose --evidence-dir docs/r2-verification/evidence/R8`.
- Required behavior: Accept `accept(if c { 18446744073709551615 } else { 1 })` for a `u64` parameter and print the large unsigned value when `c` is true.
- Observed behavior: Check and run both exit 1 with `branches have mismatched types: u64 vs i64`; stdout is empty.
- Controls: An explicit `u64` binding prints `18446744073709551615\n`. Two high unsigned argument branches print `18446744073709551614\n`. Both check and run successfully.
- Source trace: The signed-only literal metadata excludes values above i64.max, so the fitting-literal destination rule is skipped.
- Worker branch: `t3/verify-u64-branch-join`.
- Report and full evidence commit: `ed8af27f455123512ceb675cacd3e9dafeb7316b`, path `docs/r2-verification/R8.md`.
- Raw evidence checkpoint: `e7c3d1da1c1cfc54e43deffaa05822da1c70ec9c`. Output records: `docs/r2-verification/evidence/R8/results.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `be11aaf26b1ede537e7756971c68bfcbf48800d1735db6f03a708b77bbafd514`.

### R9

Composite equality compares relative offsets instead of target identity. Verdict: **CONFIRMED**.

- Compiler source: `src/codegen_types.h:1262 and :1307–1308`.
- Reproduction case: `test/bug_hunt_r2/codegen_values/relative_reference_equality.goose; smaller cases test/r2_verification/R9/same_target.goose and different_target.goose`.
- Reproduction command: `build-r2-verify/goose test/bug_hunt_r2/codegen_values/relative_reference_equality.goose -O0`.
- Required behavior: Equal records that refer to the same target compare true; equal payloads with different reference targets compare false.
- Observed behavior: At `-O0` and `-O2`, `same_records false` and `different_records true`. Programs exit 0; the original output checker exits 1. Both smaller three-node cases also reproduce at both levels.
- Controls: Direct same-target identity is true; different-target identity is false; null equality and self-comparison are true. All four controls pass at both levels.
- Source trace: Composite equality chooses `memcmp` for relative-reference members and compares stored offsets. The decoded target addresses differ from those offsets. Nested layouts and other composite callers were not executed.
- Worker branch: `t3/composite-relative-equality`.
- Report and full evidence commit: `357925983d9a577b6861783a197686e58d849ee7`, path `docs/r2-verification/R9.md`.
- Raw evidence checkpoint: `a25476fe17d9bf31f099665059ba413e758e5567`. Output records: `docs/r2-verification/evidence/R9/checker/O0.json; checker/O2.json; verification-summary.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `934401a7de32bbf35434722c1f12836f8baba747dacb5eb524be03bc9305a58d`.

### R10

Pending-array inference checks push and append arguments twice. Verdict: **CONFIRMED**.

- Compiler source: `src/typecheck_builtins.h:516 and :521; repeated checks at :687 and :703`.
- Reproduction case: `test/bug_hunt_r2/types_exprs/pending_push_recheck.goose and pending_append_recheck.goose`.
- Reproduction command: `python3 test/r2_verification/R10/check.py --goose build-r2-verify/goose`.
- Required behavior: Infer the pending array element type from the push/append block, accept the single `x = 2` assignment, and print `[1]2\n`.
- Observed behavior: Both pending-array cases exit 1 with `cannot assign to let x (§4.4)`; stdout is empty.
- Controls: The explicitly typed push and append cases both print `[1]2\n` and exit 0.
- Source trace: The pending-array inference pass checks an argument and records its assignment effect; normal builtin validation checks it again.
- Worker branch: `t3/verify-pending-array-inference`.
- Report and full evidence commit: `76233242c4513cb43a3c9bd141c05b1de00f7755`, path `docs/r2-verification/R10.md`.
- Raw evidence checkpoint: `202e2f7e883227640f9a3e4e0469519f1ab5b16c`. Output records: `docs/r2-verification/evidence/R10/results.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `db2197bd866b87aa145b5044abecba17e98de13da99c13dfac1ec7abe200fa19`.

### R11

Switching a const enum to variable mode removes const. Verdict: **CONFIRMED**.

- Compiler source: `src/resolve.h:208–214; src/typecheck.h:1046`.
- Reproduction case: `test/r2_verification/R11/fixtures/alias_const_enum.goose and generic_const_enum.goose`.
- Reproduction command: `python3 test/r2_verification/R11/verify.py --goose "$PWD/build-r2-verify/goose"`.
- Required behavior: Reject integer payload writes through `Frozen..` where `Frozen = const E`, and through generic `T..` where `T = const E`.
- Observed behavior: Both checks exit 0. Both `-O0` runs print `2\n` and exit 0 after the const payload write.
- Controls: Written `const E..`, written `const T..`, and an already-variable-mode const alias all exit 1 with `cannot assign through this path (const, or a read-only instantiation, §9.5)`.
- Source trace: Alias enum-mode conversion omits the resolved target qualifier. Generic enum substitution also creates a new enum type without the bound type's const flag.
- Worker branch: `t3/verify-const-enum-mode`.
- Report and full evidence commit: `30ae787935d17d12504ce954d1f90fb922438d1c`, path `docs/r2-verification/R11.md`.
- Raw evidence checkpoint: `35772eb12c554a108196044c8e14baa5c739788e`. Output records: `test/r2_verification/R11/results.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `6d5b0669b39e876c0fc17d8a42aad689c70008c4bc04d4333211bc8663b73f3a`.

### R12

Forward alias-chain resolution drops an intermediate const qualifier. Verdict: **CONFIRMED**.

- Compiler source: `src/resolve.h:192–195 and :216–220`.
- Reproduction case: `test/r2_verification/R12/fixtures/alias_const_chain_forward.goose`.
- Reproduction command: `build-r2-verify/goose run -O0 test/r2_verification/R12/fixtures/alias_const_chain_forward.goose`.
- Required behavior: For `A = B; B = const C; C = Item`, reject the field write through `A` regardless of declaration order.
- Observed behavior: Check exits 0. Run prints `2\n` and exits 0 after the write.
- Controls: Reversing the alias declarations and directly using `B` both reject the write with the expected const diagnostic, exit 1.
- Source trace: The unresolved-alias traversal does not collect the intermediate const flag; final substitution retains only the original and final target flags.
- Worker branch: `t3/verify-forward-alias-const`.
- Report and full evidence commit: `75c13d787a0c3663c6b8871daf34e5e4975d63ac`, path `docs/r2-verification/R12.md`.
- Raw evidence checkpoint: `b05da09886bb16f63d740b63ec224773c6858a64`. Output records: `test/r2_verification/R12/evidence/focused_results.json; forward_run.json` (paths are in that worker commit; short filenames share the preceding directory).
- Compiler SHA-256: `e2b28ecf0a15d4db24ac89d8a92f32d13aadc0b7c6b526e033ff1c56a1017c4b`.

## Worker completion and handoff

All twelve workers started and completed. Failed workers: **none**. Workers that never started: **none**. Pending workers: **none**. Each worker committed its scratch sources and evidence. All worker report commits were checked for baseline ancestry, retention on their worker branch, report presence, and changes restricted to documentation and test paths. No worktree was deleted.

The consolidated branch changes only this report. The raw worker evidence stays in the retained branches and commits named above. No fix or PR was made during this wave. The suggested fix order is R5, R9, R11, R12, R7, R6, R3, R4, R1, R2, R10, R8.
