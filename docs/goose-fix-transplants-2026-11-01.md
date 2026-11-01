# Goose fix transplants — 2026-11-01

All five T3 workers completed in separate T3 worktrees. R5 and R9 are PR-READY.
F1 and F8 already exist on the requested target, leaving no new PR delta; F7
requires substantive reconciliation with the current decoder. Those three are
NEEDS REWORK under the requested binary verdict scheme, rather than fresh PRs.
No pushes or PRs were made. Source branches were left untouched. Each worker
removed its generated build/test artifacts and reported a clean worktree.

## Scope and payload ruling

Target for every branch: `8cf274d4d3b6388426b416e108230ead530301a1`.
Supplied old base: `cbbef90b7f6107374c6fe9f1ec0ef405ed4957b8`.
The supplied baseline was accepted without rediscovery: 5,733 passes, two known-red
shared-native benchmark-lock failures, and tree-sitter corpus 28/28.

The owner subsequently required ORIGINAL verified fix commits only, ending at the
recorded heads. Later source-branch commits were excluded. For F1/F7/F8, even the
literal pinned `cbbef90b7..<recorded head>` contains 194 commits of unrelated
integration ancestry. The workers isolated the original two-commit test/fix pairs,
as authorized by the original-only ruling, rather than importing that ancestry.
Their actual direct base is `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
The report records both the requested range and actual payload to avoid presenting
the old-base premise as true for those three branches.

## Final local branches

| Fix | Local target branch | Head | Verdict |
| --- | --- | --- | --- |
| R5 SysV eightbyte | `fix/goose-r5-sysv-eightbyte-tx` | `55f3dcdf232f5a213ad04058076263663a1b49c8` | PR-READY |
| R9 reference equality | `fix/goose-r9-ref-equality-tx` | `dd8cfe699ef62174f205505713777741c47138d9` | PR-READY |
| F1 discarded reassociation | `fix/goose-f1-reassoc-discard-tx` | `8cf274d4d3b6388426b416e108230ead530301a1` | NEEDS REWORK — already landed |
| F7 UTF-8 | `fix/goose-f7-utf8-tx` | `8cf274d4d3b6388426b416e108230ead530301a1` | NEEDS REWORK — substantive conflict |
| F8 CR at EOF | `fix/goose-f8-cr-eof-tx` | `8cf274d4d3b6388426b416e108230ead530301a1` | NEEDS REWORK — already landed |

The last three heads are unchanged target heads, not successful transplant commits.

## Source movement since recorded verification

Ahead/behind counts use `git rev-list --left-right --count <recorded>...<source>`;
the table reports source-only commits as ahead and recorded-only commits as behind.
These are ancestry counts, not counts of additional fix commits.

| Source branch | Recorded head | Observed source head | Ahead / behind | Relationship |
| --- | --- | --- | --- | --- |
| `fix/goose-r5-sysv-eightbyte` | `5b013c02` | `7e14f5c6cf83c8f0bf64f61e41819429c56afd3a` | 1 / 0 | Recorded head is ancestor; later test commit excluded |
| `fix/goose-r9-ref-equality` | `8b70f264` | `8b70f264cf727b76cd364af8e3a65617001bfa3d` | 0 / 0 | Unmoved |
| `fix/goose-f1-reassoc-discard` | `af59edeb` | `54ffd16a3aa4c7e0c0c1389980079983b5ba59f5` | 114 / 2 | Diverged; original pair rewritten |
| `fix/goose-f7-utf8` | `1ba8dd2f` | `4f9327d52ccd05f215bc19e7869e02d025c866e8` | 132 / 2 | Diverged; original pair rewritten |
| `fix/goose-f8-cr-eof` | `bae69079` | `cee48008ca847cd0a3d5bc964ee5c597655559af` | 134 / 2 | Diverged; original pair rewritten |

## Verification comparison

| Fix | Focused evidence | Full runner | Corpus |
| --- | --- | --- | --- |
| R5 | `check_mixed_abi.py`: 16/16 | 5,730 pass / 5 known-red lock failures | 28/28 |
| R9 | 28/28 JIT, 8/8 native, 2/2 reproduction; original 8 JIT runs included in 28 | 5,754 pass / 5 known-red lock failures | 28/28 |
| F1 | 6/6 | 5,729 pass / 6 failures; four environment failures subsequently pass targeted rechecks, leaving two known-red lock failures | 28/28 |
| F7 | 10/10 on unchanged target | 5,730 pass / 5 known-red lock failures | 28/28 |
| F8 | Original C harness 8/8; runtime I/O 22/22 | 5,733 pass / 2 known-red lock failures | 28/28 |

All full invocations exited 1; no all-green suite is claimed. R5/F7 have the same
5,735 checks as the supplied baseline, with three additional benchmark checks
blocked by the occupied lock. R9 adds 24 checks through four new fixtures: 5,759
total, +21 passes and +3 lock failures relative to baseline. F1's 5,733-pass
comparison combines one complete run and four targeted environment rechecks;
no single F1 invocation produced 5,733 passes. F1's optional broader grammar scan
also found 143 repository-file parse failures on the unchanged target; the required
28-test corpus passed. No grammar change was attempted.

The five observed lock failures are benchmark declarations, runtime, checksums,
thermal, and compatibility. F1/F8's final outstanding pair is declarations and
compatibility. Workers retained diagnostics identifying the occupied shared-native
benchmark lock. They did not remove or bypass it. These are reported as the known-red
lock condition; the observed failure count is not silently equated to the baseline's two.

## R5 — SysV eightbyte classification

Source range `cbbef90b7..5b013c02`: solely
`5b013c02225763c920cea1380eaa6cbf4120525c`. Transplanted to
`55f3dcdf232f5a213ad04058076263663a1b49c8`.
No conflicts or manual resolutions; the patch matches byte-for-byte.
An initial full-branch attempt included later `7e14f5c6`; after the owner's ruling,
the worker removed it from its own tx branch and reran final validation.

Built Release with CMake/Ninja, then ran:

```sh
python3 test/bug_hunt_r2/tinycc/check_mixed_abi.py --goose build/goose --cc cc
env PATH=/usr/bin:/home/dev/.local/share/mise/installs/clang/23.1.3/bin:$PATH CMAKE_BUILD_PARALLEL_LEVEL=2 python3 -u test/run_tests.py --exe build/goose --profile baseline --cc native --require-clang -j 8
python3 tree-sitter/build.py
(cd tree-sitter && node_modules/.bin/tree-sitter test)
```

Focused 16/16 covers four cases, O0/O2, JIT/native. Final full-run log:
`/tmp/goose-transplant-r5-logs/full-runner-original-payload.log`.
Focused/corpus logs: `focused-original-payload.log`, `corpus-original-payload.log`
in the same directory. Detailed worker report: `/tmp/goose-transplant-r5-report.md`.
Verdict: **PR-READY**, with known-red lock caveat.

Original PR draft: final source-worker message, position 148, in
[Goose R5 fix: SysV eightbyte classification](t3-thread://v1/mcp:6c927cde-320e-46d8-bc60-512dead7ff27).
Verbatim extraction `/tmp/goose-transplant-r5-original-pr-description.md`; also
preserved below so it does not depend on temporary-file retention.

## R9 — reference equality

Source range `cbbef90b7..8b70f264`, oldest first:

1. `3635188324fb96687c1c17cbc0d47dbd633671f6`
2. `862e8e27569975ea166fe6a78ac79aaf3b39a069`
3. `8b70f264cf727b76cd364af8e3a65617001bfa3d`

Transplanted commits: `6abc8064`, `7cdbba8f`, then
`dd8cfe699ef62174f205505713777741c47138d9`.
No conflicts or manual resolutions. Automatic merges preserved packed-word handling.
Built Debug with CMake/Ninja. Ran the historical focused checker against 14 fixtures
at O0/O2, four original fixtures through native builds, and the retained reproduction.
Full command:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=2 mise exec clang@23.1.3 -- python3 -u test/run_tests.py --exe build/goose --profile baseline --cc native --require-clang -j 8
```

Corpus generated and tested in tree-sitter, 28/28. Logs directory:
`/tmp/goose-transplant-r9-logs/`; final runner `full-corrected.log`, focused
`focused-runs.json`, native `native-focused.json`, reproduction `reproduction.json`,
corpus `corpus.log`. Detailed report: `/tmp/goose-transplant-r9-report.md`.
Verdict: **PR-READY**, with known-red lock caveat.

Original PR draft: final source-worker message, position 108, in
[Goose R9 fix: reference equality](t3-thread://v1/mcp:6482e6c2-0c46-4d45-85ab-074e184403a9).
Verbatim extraction `/tmp/goose-transplant-r9-original-pr-description.md`; preserved below.
Earlier supplementary source record: `fix/goose-r2-r9:docs/r2-fixes/R9.md`.

## F1 — discarded reassociation

Requested range `cbbef90b7..af59edeb` includes unrelated ancestry. Actual payload
`ad75c5af..af59edeb`, oldest first:
`0d980e71e113b6de7cd6a47858d0ed95ffae49b3`,
`af59edeb4bd31d88b597e444889776d8a112516f`.
Both eligible cherry-picks were empty and skipped, with no conflicts. Master already
contains their complete combined patch in `350af9d8cbd10d9652fcb914c78125e78e4057fe`
(upstream #131). Target remains `8cf274d4`; no empty commits were manufactured.

Before the original-only ruling, the worker attempted unrelated `b7daba96` from the
literal range. It conflicted add/add in `test/cli_definitions.py` (changed imports,
`invoke(..., env=None)`, and expanded acceptance coverage). No resolution was forced;
the attempt was aborted. Conflict record: `/tmp/goose-transplant-f1-conflict.diff`.
This excluded attempt is not part of the final payload.

Built Debug; `/tmp/goose-transplant-f1-focused.py` passed 6/6 executions of
`reassoc_discarded_value.goose`, expected `3 3 1 3`, with two valid O2 reassociations.
Full command selected installed Clang 23 via PATH and ran
`python3 test/run_tests.py --exe build/goose --profile baseline --cc native --require-clang -j 4`.
That exposed Conda's linker to GCC: four sanitizer checks failed to link.
`MISE_CLANG_VERSION=23.1.3 python3 /tmp/goose-transplant-f1-environment-rechecks.py`
passed all four using the system linker. Complete full-run log:
`/tmp/goose-transplant-f1-full-clang23.log`; recheck log:
`/tmp/goose-transplant-f1-environment-rechecks.log`. Required corpus log:
`/tmp/goose-transplant-f1-corpus-only.log`. Detailed report:
`/tmp/goose-transplant-f1-report.md`.

Verdict: **NEEDS REWORK as a new PR candidate — already landed, zero delta**.
Original drafted PR description: **not found** in pinned/live source trees or
surviving evidence. Source commit messages survive in
`/tmp/goose-transplant-f1-source-record.log`; landed description is in `350af9d8`
([upstream #131](https://github.com/aardappel/goose/pull/131)). No replacement draft
was invented or represented as the original.

## F7 — UTF-8 continuation bytes

Requested range `cbbef90b7..1ba8dd2f` includes unrelated ancestry. Actual payload
`ad75c5af..1ba8dd2f`, oldest first:
`aa4615b5e4aa1a5e958e1641c09abcd61fabaff8`,
`1ba8dd2f364eb360245f6bfc3c9b8371cbe4ca35`.
First pick conflicted add/add in `test/stdlib/stdlib_utf8.goose`.
The decoder has changed meaning: current code validates scalar ranges and consumes
maximal subparts. For bytes E2 82 41, the original fixture expects
`[65533,65533,65]`, while current semantics expect `[65533,65]`.
Eleven expected values and one comment were deliberately adapted previously.
This is substantive. The worker stopped and aborted; no resolution committed,
second commit not attempted. Target remains `8cf274d4`.
Conflict evidence: `/tmp/goose-transplant-f7-conflict.diff` and
`/tmp/goose-transplant-f7-fixture-semantic.diff`. Repository corroboration:
`rebase-notes/2026-10-27/conflicts.jsonl` and `report.md`, describing upstream
`9a8adc29` superseding this historical decoder fix.

Original verification record: `7e4dd787:test/verify_goose_f7_utf8/README.md`.
Built Debug. Focused `/tmp/goose-transplant-f7-focused.py` passed 10/10 native/JIT
runs of both UTF-8 fixtures against current expectations, including after abort.
Full command:

```sh
PATH=/tmp/goose-transplant-f7-toolchain:$PATH python3 -u test/run_tests.py --exe build/goose --profile baseline --cc native --require-clang -j 8
```

The temporary toolchain exposes only Clang symlinks to preserve GCC's system linker.
Final logs: `/tmp/goose-transplant-f7-full-runner-corrected.log`,
`/tmp/goose-transplant-f7-focused-after-abort.log`, `/tmp/goose-transplant-f7-corpus.log`.
These validate the unchanged target, not a transplanted fix. Detailed report:
`/tmp/goose-transplant-f7-report.md`.
Verdict: **NEEDS REWORK — substantive conflict; historical fix superseded**.

Original PR draft: **unavailable** in surviving source/evidence records. Historical
landing record `68aeb3fb:docs/goose-fix-landing-status.md` points to missing
`/tmp/goose-fix-landing-evidence/F7/report.md`. No draft was invented.
Additional read-only corroboration from
[Goose upstream PRs round 2: F2, F4, F7](t3-thread://v1/mcp:615d8018-afd9-4f3b-8bee-c60cf51de448),
messages at positions 14 and 81: F7 was skipped because upstream #108 already
validated UTF-8 continuation bytes. This is historical context, not permission to
publish anything in this task.

## F8 — CR at EOF

Requested range `cbbef90b7..bae69079` includes unrelated ancestry. Actual payload
`ad75c5af..bae69079`, oldest first:
`7d01f0ff3fbd7512a73b56c953d30a8b0d154f5e`,
`bae690797a64328c21b47b2054a744a99136468d`.
Both picks became empty after mechanical resolutions and were skipped:

- Test pick: two content-conflict hunks in `test/runtime_io.py`, module description
  and cases list. Retained HEAD's superset: original CR cases plus NUL/70,000-byte
  coverage. No expected values changed.
- Fix pick: one conflict each in `src/runtime/runtime_os.h` and
  `src/runtime_inline.h`. HEAD already has the identical intended newline guard;
  retained it along with newer stdin locking and `gs_os_getc_stdin()` calls.

Conflict logs: `/tmp/goose-transplant-f8-test-conflict.diff` and
`/tmp/goose-transplant-f8-fix-conflict.diff`. No substantive adaptation committed.
Master already has the fix through `4df99ae145d4217d831527f30b3cbdd0c523003e`
(upstream #132); target remains `8cf274d4` with no new commits.

Original verification: `verify/goose-f8-cr-eof:test/verify_cr_eof/REPORT.md`.
Built Release. Extracted original checker passed 8/8 (`check_cr_eof.py --ref HEAD`);
current runtime I/O superset passed 22/22 with native/JIT. Full command:

```sh
PATH=/tmp/goose-transplant-f8-toolchain:$PATH python3 -u test/run_tests.py --exe build/goose --profile baseline --cc native --require-clang -j 8
```

Logs: `/tmp/goose-transplant-f8-focused-c.log`, `/tmp/goose-transplant-f8-focused-io.log`,
`/tmp/goose-transplant-f8-full-corrected.log`, `/tmp/goose-transplant-f8-corpus.log`.
Detailed report: `/tmp/goose-transplant-f8-report.md`.
Verdict: **NEEDS REWORK as a new PR candidate — already landed, zero delta**.
Original PR draft: **unavailable** in surviving source/evidence records; historical
`2786a0f0:docs/goose-fix-landing-status.md` points to missing
`/tmp/goose-fix-landing-evidence/F8/report.md`. Landed description is in `4df99ae1`
([upstream #132](https://github.com/aardappel/goose/pull/132)); no draft was invented.

## Evidence retention and limitations

Each worker's detailed report names all exact commands, environment corrections,
superseded attempts, conflicts and cleanup paths. Absolute `/tmp` logs above are
local evidence and may disappear with temporary-file cleanup. The conclusions,
commit identities, conflict resolutions, test counts and recovered original drafts
are preserved in this committed report. Missing F1/F7/F8 drafts are explicit
handoff gaps; the brief's claim that all five remain held unpublished is contradicted
by the target history. No source ref was rewritten to fit that premise.

## Preserved original PR drafts

Historical test counts in these drafts are unchanged and are not transplant results.

### R5 original draft

# Original R5 draft PR description

Verbatim extraction from the final source worker message (position 148) in [Goose R5 fix: SysV eightbyte classification](t3-thread://v1/mcp:6c927cde-320e-46d8-bc60-512dead7ff27), dated 2026-11-01T02:10:17.049Z. No standalone original draft file was found in the source branch; the draft lives in that source record. Historical test counts below are preserved, not updated to transplant results.

> Mixed integer/float structs were being assigned one SysV ABI class for the whole value, which put their eightbytes in the wrong registers for native calls and returns.
>
> This classifies each eightbyte separately and carries mixed INTEGER/SSE pairs through argument placement, returns, spills, and register-exhaustion fallback.
>
> The retained `-O0` and `-O2` reproduction now passes in both directions. The full suite matches master’s 5,082 passing checks with no new failures, and the new focused ABI coverage passes.


### R9 original draft

Composite equality treated relative-reference offsets as reference identity, producing false results when equal targets had different encodings or different targets shared an encoding.

This compares decoded targets from their original field addresses, handles null references, and keeps relative references out of bytewise equality. Regression coverage includes nested and shared composites.

The retained reproduction passes at `-O0` and `-O2`, all 8 focused runtime runs pass, and the baseline comparison remains 3,507/3,507 checks with no new failures.
