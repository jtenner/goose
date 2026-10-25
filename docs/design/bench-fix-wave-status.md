# Goose bench fix wave

Baseline: `b2dfb157710bb2a969d5f0ec22ea66122b3a4699`.
Source: Astra design review `mcp:c782c063`, verdict BLOCK.
Coordinator: Sol, medium reasoning. Five workers: Sol, high reasoning.
Final reviewer: one Astra, high reasoning, after all five reports.

No worker may enter the migration worktree or change `bench/native_results.py`.
No merges into `feat/goose-bench-migration`. No benchmark or timing runs.
Stage 5 expansion is blocked until findings 1–9 clear review.
The artifact contract remains incomplete until finding 10 clears review.

| Finding | Worker | Branch | Head | State |
| --- | --- | --- | --- | --- |
| 1 | W1 | fix/goose-bench-input-identity | e390c25a4a745d517b2f209e49969d8cde8ad88f | not cleared for wave |
| 2 | W1 | fix/goose-bench-input-identity | e390c25a4a745d517b2f209e49969d8cde8ad88f | not cleared |
| 3 | W2 | fix/goose-bench-experiment-isolation | 68256d01cd30990527871aa38a8bb6639d27c7ac | cleared in branch; integration untested |
| 4 | W3 | fix/goose-bench-supervisor-lifecycle | 1a10b603bd427acf6397780b00f6d42e801274f7 | cleared in branch; integration untested |
| 5 | W4 | fix/goose-bench-compatibility-protocol | 0be4805b46fc7d768b6a51e3bd9b1dd6f81fc060 | cleared in branch; integration untested |
| 6 | W4 | fix/goose-bench-compatibility-protocol | 0be4805b46fc7d768b6a51e3bd9b1dd6f81fc060 | cleared in branch; integration untested |
| 7 | W3 | fix/goose-bench-supervisor-lifecycle | 1a10b603bd427acf6397780b00f6d42e801274f7 | cleared in branch; integration untested |
| 8 | W3 | fix/goose-bench-supervisor-lifecycle | 1a10b603bd427acf6397780b00f6d42e801274f7 | not cleared |
| 9 | W5 | fix/goose-bench-evidence-completeness | 76f3d10f5e1a89d13ba828b387c249533f4c450f | cleared in branch; integration untested |
| 10 | W5 | fix/goose-bench-evidence-completeness | 76f3d10f5e1a89d13ba828b387c249533f4c450f | cleared in branch; integration untested |

## Worker reports

### W2 — finding 3

- Branch: `fix/goose-bench-experiment-isolation`.
- Head: `68256d01cd30990527871aa38a8bb6639d27c7ac`.
- Report: new runs replace saved results; reports use saved environment data.
- Tests reported: 4 isolation tests and 12 migration tests passed. No timing runs.
- Design: updated `docs/design/bench-migration-stage5.md`.
- Remaining design note: canonical design file absent; D:619–623 needs environment and row dependency/configuration requirements.
- Worker reports a clean worktree. Review pending.

### W4 — findings 5 and 6

- Branch: `fix/goose-bench-compatibility-protocol`.
- Head: `0be4805b46fc7d768b6a51e3bd9b1dd6f81fc060` (two checkpoint commits).
- Report: benchmark code generation roots apply only to bench; semantic validation stays active for all commands. Type checking rejects index-qualified results (`in` and `upto`).
- Tests reported: 43 declaration checks, 17 compatibility checks, Python syntax checks, and compiler build passed. Both regressions failed on the baseline as expected.
- Documentation: updated `docs/goose_spec.md`.
- Remaining design note: document D absent; D:255–270 needs the index-result rejection rule.
- Worker reports a clean worktree. Review pending.

### W5 — findings 9 and 10

- Branch: `fix/goose-bench-evidence-completeness`.
- Head: `76f3d10f5e1a89d13ba828b387c249533f4c450f`.
- Checkpoints: `5b6fc324`, `76f3d10f`.
- Report: failed calls retain thermal readings, maximum temperature, and poll gap; timestamps are absolute when the child timer origin is unknown. Checksum encoding writes every component before returning the finite flag.
- Checks reported: compiler build, 16 thermal scenarios plus monitor checks, report tests, six checksum cases, and diff checks passed. Both defects reproduced with the original code.
- Documentation: updated `docs/bench_artifacts.md` for timestamps and complete checksums. No assigned gaps reported.
- No benchmark or timing runs. Worker reports a clean worktree. Review pending.

### W3 — findings 4, 7, and 8

- Branch: `fix/goose-bench-supervisor-lifecycle`.
- Head: `1a10b603bd427acf6397780b00f6d42e801274f7` (three checkpoint commits).
- Report: lock acquired before compilation; log readers closed at EOF; process-group ownership retained through teardown.
- Checks reported: Debug build and lifecycle checks passed (compiler blocking, EOF versus no-data, helper cleanup, lock release).
- Thermal tests: 10 scenarios passed; mismatch output-count assertion failed. Worker confirmed the same failure at baseline `b2dfb157`. This is a validation limit for final review.
- Documentation: updated stage 5 document with lock lifetime and required blocks.
- Source access gap: worker could not access review thread `mcp:c782c063`; used assigned findings from the brief.
- No benchmark runs, extra reviews, or PRs. Worker reports a clean worktree. Review pending.

### W1 — findings 1 and 2

- Branch: `fix/goose-bench-input-identity`.
- Head: `e390c25a4a745d517b2f209e49969d8cde8ad88f` (four checkpoint commits).
- Report: input collision checks, native dependency and flag hashes, build-change checks, and compiler-aware cache keys added.
- Checks reported: compiler build, 36 input checks, 25 declaration checks, and report suite passed. Correctness tests only.
- Documentation: updated artifact and stage 5 design documents.
- Limit: CMake sources generated only during the build are rejected. Reviewer must assess this limit.
- Worker reports a clean worktree and protected file unchanged. No PR created. Review pending.

Task IDs:
- W1: `node:delegated-task:command%3Amcp%3A1b8f836a-0faf-40e1-b6aa-38e668e623fe%3Adelegate-task%3Agoose-bench-wave-w1-v1`
- W2: `node:delegated-task:command%3Amcp%3A1b8f836a-0faf-40e1-b6aa-38e668e623fe%3Adelegate-task%3Agoose-bench-wave-w2-v1`
- W3: `node:delegated-task:command%3Amcp%3A1b8f836a-0faf-40e1-b6aa-38e668e623fe%3Adelegate-task%3Agoose-bench-wave-w3-v1`
- W4: `node:delegated-task:command%3Amcp%3A1b8f836a-0faf-40e1-b6aa-38e668e623fe%3Adelegate-task%3Agoose-bench-wave-w4-v1`
- W5: `node:delegated-task:command%3Amcp%3A1b8f836a-0faf-40e1-b6aa-38e668e623fe%3Adelegate-task%3Agoose-bench-wave-w5-v1`

## Review

All five workers reported. The single Astra reviewer completed on `gpt-6-astra` with high reasoning. Overall verdict: **BLOCK**. No fixes are merged on the coordinator branch. Worker tests are reported results, not independent verification. Cross-branch integration has not been tested.

Reviewer task: `node:delegated-task:command%3Amcp%3A1b8f836a-0faf-40e1-b6aa-38e668e623fe%3Adelegate-task%3Agoose-bench-wave-astra-review-v1`.

All five branch heads matched the reports before review launch. Review is read-only.

### Astra final assessment

Overall **BLOCK**. Findings 1, 2, and 8 are not cleared for the wave. Findings 3, 4, 5, 6, 7, 9, and 10 are cleared in their branches; finding 4 remains subject to finding 8. No integration build or merge was performed. Stage 5 expansion remains blocked. Finding 10 is cleared in W5, but the complete integrated artifact contract is not established.

#### Required follow-up

- Finding 1 / P1 integration conflict: W3 `src/main.cpp:1878` finalizes an artifact on lock failure before W1 collects sidecars, imports, and native sources in `run()`. Verify paths before finalization or suppress unverified writes. Add an occupied-lock input-preservation check. Source ordering confirmed; integrated execution not performed.
- Finding 2 / P1: W1 `src/main.cpp:1988` scans generated C with `CFlags()` while final compilation adds `-pthread` from `src/build.h:73`. A header selected under `_REENTRANT` can escape dependency records. Use actual compile arguments for scans; test conditional headers and build-time changes. Reviewer independently confirmed the preprocessor difference.
- Finding 8 / P2: W3 `src/bench.cpp:215–216` sends SIGKILL, ignores its result, and clears group ownership without confirming helper termination. `lineExit()` reaps only the direct child. The lifecycle test adds a separate wait that production lacks. Confirm group cleanup and handle failures before lock release or the next row; test at the production release point.
- New P2 CMake compatibility defect: W1 `src/main.cpp:1940` scans every compile-database entry. An unrelated EXCLUDE_FROM_ALL target with a generated source can reject a valid selected target. Restrict scans to the selected target dependency closure. Reviewer confirmed this with a temporary CMake check. Rejection of required build-generated sources is a separate restriction.

The coordinator checked the cited committed source paths and confirmed the flag mismatch, unchecked group stop, early finalization ordering, and all-entry CMake scan. The coordinator made no source fixes or integration changes.

#### Review test evidence

- W1: synthetic report suite passed; compiler preprocessor check confirmed the missing flag. Full 36-check execution suite not repeated.
- W2: all four mock-state tests passed independently; no cross-run merge remains.
- W3: occupied-lock compiler blocking, listing, compiler launch after release, EOF/EAGAIN handling, and resource checks passed independently. Helper tests show eventual SIGKILL, not production cleanup completion before release.
- W4: 13 ordinary-command compatibility checks and all 43 declaration checks passed independently. Execution-command rejection covers both index forms. Benchmark execution checks omitted.
- W5: 16 scripted thermal scenarios and monitor checks passed independently, including five failure cases; synthetic report checks passed. Six checksum cases reviewed; worker execution results not independently repeated.
- W3 thermal mismatch output-count failure is consistent with a baseline test error. W5 changes the expected count from two to one; its scripted suite passed.

#### Scope and remaining design work

All baseline-to-head diffs, changed tests, and documents for the five exact supplied heads were read. No changed file was unread. Canonical design is absent at worker heads; reviewer read relevant sections from `b4c3ae23`. D:255–270 still needs index-result rejection, and D:619–623 still needs environment and retained-row identity requirements.

The source review thread was unavailable. Raw worker test logs were not supplied. W3/W4 CLI checks used existing worker binaries; synthetic C++ checks compiled reviewed source. Cross-toolchain behavior, integration, performance, and memory costs remain unverified. No benchmark or timing runs were made.

Shared edits need reconciliation in `src/main.cpp`, `src/bench.cpp`, report code/tests, `test/run_tests.py`, artifact rules, and design documents. W1/W3 stage-block text competes. Preserve W2 state-replacement rules and W1/W5 artifact rules during later integration. No source was edited or branch merged by the reviewer.
