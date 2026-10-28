# Goose round 2 fix wave

PROGRESS CHECKPOINT: 11 findings accepted; 1 worker report pending. This is not the final wave verdict.

Report branch: `coordinate/goose-r2-fix-wave`. The final handoff will name the report commit.

Manifest: `aeef7d0f:docs/goose-r2-verification-wave.md`, read before any fix worker started. All twelve workers have started in manifest order, with at most eight active. One finding is assigned to each worker. No item remains queued.

The first eight fixes retain original baseline `3ef85aa33971632971c80665f4b3dca7d4131dbc`. After the required measurement holds closed, current master was `67ad0726167292029f3dce9c28e370db48e625cc`; the last four workers were told to start there and reproduce their finding before changing code. Their final reports must give the exact baseline used. The existing eight branches were not rebased.

| Finding | Fix branch | Accepted head commit | Verdict |
| --- | --- | --- | --- |
| R5 | `fix/goose-r2-r5` | `3e7a2ba5c14559e2dc2cc0ca9d6f4ace2bc5400f` | fixed and READY TO MEASURE |
| R9 | `fix/goose-r2-r9` | `d2347a9070f2c9097bd7ca8b812e16778c140a48` | fixed and READY TO MEASURE |
| R11 | `fix/goose-r2-r11` | `b3565fb3b9594683df90ac0147a09e29fbdfe6d0` | fixed and READY TO MEASURE |
| R12 | `fix/goose-r2-r12` | `0be7c226df0b418b91a512103ddafead8e9fb558` | fixed and READY TO MEASURE |
| R7 | `fix/goose-r2-r7` | `4e1b9e5ea438d81a50893e567f0bf0259fb522fe` | fixed and READY TO MEASURE |
| R6 | `fix/goose-r2-r6` | `fc7ce065a9e1baca023bea6810b246f5e4b96b7d` | fixed and READY TO MEASURE |
| R3 | `fix/goose-r2-r3` | `4158ce65cb63efe8f57febfe6ecfa4ce022aa17b` | fixed and READY TO MEASURE |
| R4 | `fix/goose-r2-r4` | `636fd5445715827b6795b4414b1b8ab28487b72b` | fixed and READY TO MEASURE |
| R1 | `fix/goose-r2-r1` | `dd8c82c55e65706e5f3d54f0befc57a4dbd8a129` | fixed and READY TO MEASURE |
| R2 | `fix/goose-r2-r2` | `e63e314fd468962a054050c67462a61fc92628bd` | fixed and READY TO MEASURE |
| R10 | `fix/goose-r2-r10` | Pending final report | Pending worker validation and acceptance |
| R8 | `fix/goose-r2-r8` | `276bfa4b6ea0e83b9bd9c916a25a8815f98f0673` | fixed and READY TO MEASURE |

## Accepted test evidence

| Finding | Recorded-baseline proof | Fixed focused/area checks | Completed full suite | Limits |
| --- | --- | --- | --- | --- |
| R5 | 32 expected JIT output failures; all programs exit 0 and all 48 native controls pass | 96 ABI execution checks pass | 5018 pass; 3 failed groups; status 1 | Runtime/checksums reproduced on baseline; fixed declarations remains lock-blocked although baseline passes 43 checks; unnamed mixed va_arg outside scope |
| R9 | Eight programs exit 0 and fail exact output checks; includes cache regression on baseline and pre-cache fix | 28 focused pass | 5040 pass; 4 failed groups; status 1 | Same four lock failures on original baseline and final fix; blocked success paths unverified |
| R11 | 252 pass; 2 exact R11 failures | 254 pass | 5030 pass; 0 failed groups; status 0 | Normal native-layer, JIT, platform and GPU skips; see retained report |
| R12 | 30 pass; 3 exact R12 failures | 33 pass | 5030 pass; 0 failed groups; status 0 | Normal native-layer, JIT, platform and GPU skips; see retained report |
| R7 | Eight exact regression cases fail; controls pass | 29 focused pass; 2 mixed-break controls pass; 1974 area pass | 5058 pass; 2 failed groups; status 1 | Both named scripts later pass on baseline/fix (43 and 38 checks); three later fixed driver scripts pass |
| R6 | 22 pass; 3 exact R6 positive-fixture failures | 31 pass | 5030 pass; 4 failed groups; status 1 | checks beyond each functional script's early lock failure remain unverified |
| R3 | 6 positive runs and 1 const-diagnostic assertion fail for R3; controls pass | 11 pass; 206 area pass | 5038 pass; 1 failed groups; status 1 | declaration diagnostic assertion remains unavailable after early lock error |
| R4 | 29 required observations, including 3 exact R4 failures | 29 pass | 5024 pass; 5 failed groups; status 1 | five lock-dependent success paths remain unavailable in the final suite |

| R1 | Current-baseline reproduction and four positive regression fixtures fail with the repeated-assignment diagnostic; controls pass | 48 pass on final rebuilt compiler | 5089 pass; 1 failed group; status 1 | Declaration lock error reproduced on baseline; fixed retry passes 43 checks; tracked build inputs/config match after restoration |
| R2 | Primary checker 8/14 pass and 6 exact failures; expanded forms 10 intended failures and 2 controls pass | 26 pass | 5069 pass; 5 failed groups; status 1 | All five fixed scripts later pass; baseline checksums/thermal reproduce lock error, other three pass |

| R8 | Recorded baseline 67ad0726: reproduction has 2 expected failures/4 passing controls; final focused fixtures have 14 passes/17 exact expected failures | 6 reproduction and 31 focused checks pass | 5100 pass; 0 failed; status 0 | Normal platform/native-layer/JIT skips |

Each accepted head exists, remains on its named branch, descends from its recorded baseline, and contains the intended source diff plus focused tests and evidence. The orchestrator read the source diff, worker report and final status/provenance records. It did not rerun worker tests. The complete test commands, streams, statuses, exact normal skips and source/binary identities remain in each immutable worker head at `docs/r2-fixes/RN.md` and `docs/r2-fixes/evidence/RN/`. Read them with `git show HEAD:PATH`, substituting the table head and path.

R1, R2 and R8 use baseline `67ad0726167292029f3dce9c28e370db48e625cc`; the accepted earlier eight use `3ef85aa33971632971c80665f4b3dca7d4131dbc`. Test totals differ with the baseline, fixtures and build configuration. Branches were validated independently; this wave has not tested a combined fix branch.

## Performance handoff

All accepted items are READY TO MEASURE. No implementation performance measurement was performed in this wave. These are source costs and proposed workloads, not measured performance claims. A later coordinator must obtain the global lease, compare against the stated baseline, and park a clear loss.

- R5: classify each SysV eightbyte and allocate integer/SSE banks together; shared pair-register type selection/load/store/spill checks also change. Layout/array/union metadata traversal scales with fields/elements/nesting; no added heap allocation or copy pass. Workloads: scalar/homogeneous/mixed JIT calls and returns, register limits, nested/array/bitfield/union layouts and callbacks. ARM64/PE checks are host compile-only, not native runtime validation.
- R9: decode reference targets at original storage; structural equality replaces byte comparison for affected layouts. Compiler cache keys visit array/generic-argument metadata and can allocate strings/helpers; runtime walks scale with visited fields/elements/encodings, with no new runtime heap allocation. Workloads: fixed/nested/variable composites, arrays/ranges, mixed pool/self origins in both cache orders, and scalar controls.
- R12: qualifier OR work in the existing alias walk; constant local storage and no new traversal or heap allocation. Workloads: short/long chains, declaration order, conditional activation, and an alias-light compiler control.
- R11: constant flag work on alias and generic enum conversions; no added allocation or copy, with an existing outer const-node copy avoided on one path. Workloads: enum-heavy compilation/editor checks, const/plain aliases, generic bindings and a general compiler control.
- R7: one reachability check; a mixed-break error now follows one necessary existing value check, which can scale and allocate with the expression. No new traversal or storage for reachable ordinary breaks. Workloads: ordinary valued/bare breaks, value joins, resizable joins and large typechecking sources.
- R6: one condition/kill-list walk and existing type/flow storage for new facts. This can add TypeExpr/TypeRef/map allocations and retained AST state. Workloads: scalar/optional/compound while conditions, global facts, break joins and deferred editor checks.
- R4: reads the already-resolved parameter kind; no new allocation, copy, substitution or traversal at the changed gate. Workloads: concrete/generic block calls, scalar/untyped/fixed-array/explicit-slice controls.
- R1: every equality check saves flow, including scalar/optional/same-type controls. Snapshot scans/copies grow with visible locals, globals and kill state and can allocate beyond inline capacities; adapted operands are restored/rechecked to retain storage safety. Workloads must include many comparisons with large flow state as well as array/slice adaptation.
- R2: snapshot and restore for inferred generic struct checks only; scans/copies grow with visible flow state, can allocate and can remain live in nested literals. Workloads: pure/side-effecting named and positional inferred literals, explicit controls, many locals/globals/kills and nested/generic uses.
- R8: constant flag and signed/unsigned bound checks in shared joins, break metadata and numeric adaptation/diagnostics; no added Val storage, container, loop, copy or heap allocation. Newly accepted named constants can use existing dependency tracking. Workloads: common signed joins, comparable high/high u64 controls, nested match/break joins and numeric-heavy compiler inputs.
- R3: one existing reference-adaptation call per untyped block argument; new reference metadata and possible rollback storage, with some work proportional to variant field count or field-path depth. No backing-array content copy. Workloads: block controls, field iteration/forwarding, nested field paths, variant fields and normal compiler workloads.

## Baseline and setup failures

The following shared-native lock failures were observed on the unmodified original baseline and the corresponding fixed full runs: `benchmark declarations` (R3 and R4), `benchmark runtime` (R4, R6 and R9), `benchmark checksums` (R4, R6 and R9), `benchmark thermal` (R4, R6 and R9), and `benchmark compatibility` (R4, R6 and R9). The diagnostic is `shared-native benchmark lock unavailable or occupied`. These are environment limits, not introduced compiler defects. Checks after an early lock failure remain unavailable; the final full suites for R3, R4, R6 and R9 are not all-pass results. No lock was forced, removed or bypassed.

R5 final lock failures are `benchmark declarations`, `benchmark runtime` and `benchmark checksums`. Runtime/checksums reproduce on the original baseline; compatibility also failed with the baseline lock diagnostic in an earlier attempt but passes in the final fixed suite. Declarations passes 43 baseline checks yet stays lock-blocked in fixed follow-up, so it is not claimed as an R5-observed baseline failure. That fixed functional check remains unavailable. No introduced compiler defect is inferred from the lock rejection.

R7 had transient full-suite lock failures in `benchmark declarations` and `benchmark runtime`. Those failures did not recur in the original-baseline comparison. Both unchanged scripts then passed on baseline and fix, with 43 and 38 checks respectively. The fixed `bench_checksums.py`, `bench_thermal.py` and `bench_report.py` follow-ups also passed, completing checks skipped after the early runtime-group error. This is passing follow-up evidence, not a claim that R7 reproduced those failures on master.

On baseline `67ad0726167292029f3dce9c28e370db48e625cc`, R1 also reproduced `benchmark declarations`; R2 reproduced `benchmark checksums` and `benchmark thermal`. R1 then passed the fixed 43-check declaration retry. All five R2 affected scripts passed on the fixed follow-up; its baseline declaration/runtime/compatibility scripts passed and are not claimed as reproduced baseline failures.

R1 and R2 also repaired local CMake/toolchain setup before their successful builds. R1 initial configuration could not find `-lstdc++`; a scoped C++ wrapper selected host headers/libraries. R2 first lacked its Clang C++ driver on PATH, then could not link host C++ libraries through the package sysroot; explicit installed driver/toolchain/sysroot flags corrected this. Raw configure/build statuses and stderr are retained in their reports. These setup failures are not product defects.

R8 also corrected local Clang driver/configuration setup: an initial Clang 19/23 driver mismatch was interrupted and excluded; a cached configuration lost C++ include settings, and another mixed host/Conda library setup failed to link. A fresh explicit Clang 23 C/C++ configuration with host toolchain/sysroot flags built successfully in the same directory. Those setup attempts are not validation or product failures. Final R8 full-suite and post-suite focused checks pass.

R12 ran a full suite on the unmodified original baseline and observed 18 setup failures from an installed but unset Clang mise shim. They are named below. Process-scoped Clang 23.1.3 selection corrected these failures; the final R12 and R11 suites pass. Earlier setup errors in other worker attempts were kept separate from product defects.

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

The expected baseline failures of newly added R3/R4/R6/R11/R12 regression tests prove the assigned findings. They are not additional pre-existing suite failures. Initial fixture/harness mistakes and interrupted suites are recorded in each worker report and are not accepted validation.

## Worker and scope record

The first R11 and R9 assignments failed during work because the selected model was at capacity. Each was retired and relaunched once in a fresh isolated worktree with GPT-6.1-Sol and high reasoning. Retained commits and evidence were preserved. Both replacement workers are now accepted. No Claude model was used.

F18, F19 and the Starshine/Binaryen comparison required heavy-work holds. Owned long commands were stopped, process/queue state was checked, and QUIET ACK was sent only after a clear scan and owner confirmations. Correctness work resumed only after each explicit window closure. Interrupted attempts do not supply full-suite counts.

Nothing was landed on master by this wave. No PR, push, or upstream filing was made. The global measurement lease was not used or transferred. The consolidated branch changes only this report.
