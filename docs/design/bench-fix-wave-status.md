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
| 1 | W1 | fix/goose-bench-input-identity | e390c25a4a745d517b2f209e49969d8cde8ad88f | reported fixed; review pending |
| 2 | W1 | fix/goose-bench-input-identity | e390c25a4a745d517b2f209e49969d8cde8ad88f | reported fixed; review pending |
| 3 | W2 | fix/goose-bench-experiment-isolation | 68256d01cd30990527871aa38a8bb6639d27c7ac | reported fixed; review pending |
| 4 | W3 | fix/goose-bench-supervisor-lifecycle | 1a10b603bd427acf6397780b00f6d42e801274f7 | reported fixed; review pending |
| 5 | W4 | fix/goose-bench-compatibility-protocol | 0be4805b46fc7d768b6a51e3bd9b1dd6f81fc060 | reported fixed; review pending |
| 6 | W4 | fix/goose-bench-compatibility-protocol | 0be4805b46fc7d768b6a51e3bd9b1dd6f81fc060 | reported fixed; review pending |
| 7 | W3 | fix/goose-bench-supervisor-lifecycle | 1a10b603bd427acf6397780b00f6d42e801274f7 | reported fixed; review pending |
| 8 | W3 | fix/goose-bench-supervisor-lifecycle | 1a10b603bd427acf6397780b00f6d42e801274f7 | reported fixed; review pending |
| 9 | W5 | fix/goose-bench-evidence-completeness | 76f3d10f5e1a89d13ba828b387c249533f4c450f | reported fixed; review pending |
| 10 | W5 | fix/goose-bench-evidence-completeness | 76f3d10f5e1a89d13ba828b387c249533f4c450f | reported fixed; review pending |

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

All five workers reported. The single Astra reviewer is running on `gpt-6-astra` with high reasoning. No fixes are merged on the coordinator branch. Worker tests are reported results, not independent verification. Cross-branch integration has not been tested.

Reviewer task: `node:delegated-task:command%3Amcp%3A1b8f836a-0faf-40e1-b6aa-38e668e623fe%3Adelegate-task%3Agoose-bench-wave-astra-review-v1`.

All five branch heads matched the reports before review launch. Review is read-only.
