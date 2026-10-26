# Upstream rebase report

## Phase 1 baseline

- Date: 2026-10-26 UTC.
- Fork: `origin`, https://github.com/jtenner/goose.
- Upstream: `upstream`, https://github.com/aardappel/goose.
- Upstream default branch: `master` (verified with `git ls-remote --symref upstream HEAD`).
- Frozen upstream head: `a108677d300cb0e8bbb842c35a353abe67a20c6c`.
- Preview source master: `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6`.
- Merge-base: `94cc64daeabcae6f072dc1fe2b864acda5a001bc`.
- Divergence: 304 fork-only commits; 20 upstream-only commits (includes merges).
- Worktree: `/home/dev/.t3/worktrees/goose/rebase-goose-upstream`.
- Scratch branch: `rebase/goose-upstream-preview`.
- Method: `git rebase --rebase-merges upstream/master`; preserve integration merges.
- Policy: retain upstream changes in upstream code and retain fork native definitions,
  JIT, bench tooling, and const-if features. Record behavior choices below.

## Gate

Phase 1 ran only on the scratch branch while the landing thread worked.
The initial short thread ID returned `thread_not_found`; the full ID was found
as `mcp:78c3887d-2ff5-4e85-b7cc-972ab9d31510`. Its completed run and final report,
plus the committed landing status, cleared the gate before any master change.
Phase 2 is now complete. The exact heads and validation are recorded below.

## Conflicts and decisions

The merge-preserving trial completed at `3d6d571c90136a1c971cd9b2a84de7079dafe80d`.
No commits were skipped by hand. Identical recorded conflicts were reused with
Git rerere. The following list includes each conflict stop.

- `a5ab4683` — `docs/reference.md`. Retain fork native-memory isolation and lease documentation in both disputed paragraphs; keep upstream prose elsewhere. Decision: Explicit native capabilities are an exception to ordinary worker isolation.
- `1e2ccccd` — `docs/goose_spec.md`. Retain native capability exceptions in concurrency specification; retain upstream edits elsewhere. Decision: Same native sharing policy as the reference.
- `e2c51810` — `samples/README.md`. Add shared_jobs sample row; keep upstream Mandelbrot wording.
- `ae6499f9` — `src/main.cpp`. Combine fork --define help and builddefines storage with upstream default optlevel=2. Decision: Use upstream -O2 default for all runs; preserve typed CLI definitions.
- `dbe2482a` — `src/main.cpp`. Pass builddefines to CheckRoundtrip and preserve upstream quiet guard.
- `8d88c69e` — `docs/reference.md`. Keep upstream prose with explicit caller-managed raw-pointer lifetime exception. Decision: Preserve unsafe pointer interop and its separate lifetime contract.
- `2fc55d12` — `test/run_tests.py`. Add only builder_return_alignment helper/call before upstream driver section; do not duplicate moved extern/resource/package helpers.
- `923facf5` — `test/run_tests.py`. Add only worker_packet_alignment helper/call before upstream driver section; keep moved helpers once.
- `ba21e63f` — `docs/reference.md`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `dc4bb194` — `test/run_tests.py`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `dcf6ca8f` — `test/run_tests.py`. Add worker_packet_alignment after builder alignment; retain upstream driver section and avoid duplicate moved helpers.
- `2cbf9d3c (merge)` — `test/run_tests.py`. Keep worker_packet_alignment while merging builder-return-alignment; both tests must remain registered.
- `184021c2 (merge)` — `test/run_tests.py`. Keep builder_return_alignment while merging worker-packet-alignment; retain both tests.
- `46da936e` — `docs/testing.md`, `test/run_tests.py`. Add library-header helper/call and its documentation row; keep upstream sections and detailed extern-dylib documentation, without duplicate helpers.
- `af68d124 (merge)` — `test/run_tests.py`. Retain builder alignment test with worker-packet alignment test.
- `daa9c40e (merge)` — `src/codegen.h`, `test/run_tests.py`. Keep FindUnusedLiteralGlobals and library EmitExportTypes; retain builder, packet, and library header tests.
- `dbaf246b` — `docs/testing.md`. Use expanded library header variants row and preserve upstream extern-dylib row.
- `5eb6f468 (merge)` — `test/run_tests.py`. Retain builder-return and worker-packet alignment groups, matching original merge intent.
- `e9903158` — `src/codegen.h`, `test/run_tests.py`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `3e96b776` — `test/run_tests.py`. Keep upstream compiler-discovery test and fork native-example registration and acceptance execution.
- `8ef47724` — `test/run_tests.py`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `8cb04c4e` — `test/run_tests.py`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `41dc6eb3` — `src/typecheck_flow.h`. Keep upstream ForOuterVars callback without unreachable scope check; use fork Writing(v) journal for captured mutation. Decision: Retain upstream removal of unreachable nested-function scope check; preserve allocation-saving deferred journal.
- `3dfd1c80` — `samples/README.md`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `4ad36dc8` — `docs/reference.md`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `511f1005` — `docs/reference.md`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `8687a83a` — `test/run_tests.py`. Reused previously inspected identical conflict resolution through git rerere; checked no conflict markers remain.
- `c22a607f (merge)` — `docs/native_memory.md`, `src/ast.h`, `src/bce.h`, `src/builtins.h`, `src/codegen_builtins.h`, `src/codegen_types.h`, `src/typecheck_builtins.h`, `test/errors_tc/shared_extern.goose`, `test/memory/shared_native_names.goose`. Keep later raw-pointer definitions, ABI, bounds invalidation, checker/codegen dispatch, docs and updated tests from HEAD. Older shared-memory merge must not remove them. Retain other cleanly merged changes. Decision: Retain UnsafePtr extension alongside native shared memory.
- `82089354 (merge)` — `docs/design/const_if.md`, `src/codegen.h`, `src/typecheck.h`, `src/typecheck_calls.h`, `src/typecheck_expansion.h`, `test/const_if.py`, `test/run_tests.py`. Retain later const-if NeedsCaller rollback, diagnostic use locations, transaction tests, deferred-state tests and library export handling from HEAD; older integration merge must not remove repairs.
- `4357c72c (merge)` — `bench/shared_native/README.md`, `docs/design/const_if.md`, `samples/parallel_wasm/README.md`, `src/codegen.h`, `src/typecheck.h`, `src/typecheck_calls.h`, `src/typecheck_expansion.h`, `test/const_if.py`, `test/memory/conditional_shared_layout/main.goose`, `test/run_tests.py`. Keep later const-if/library repairs (including reused resolutions), benchmark provenance documentation, native acceptance size note and check_names helper that avoids growable return values.
- `52543381 (merge)` — `docs/goose_spec.md`, `docs/native_memory.md`, `src/bce.h`, `src/builtins.h`, `src/codegen_builtins.h`, `src/codegen_types.h`, `src/dump.h`, `src/runtime/runtime.h`, `src/runtime/runtime_threads.h`, `src/runtime_inline.h`, `src/typecheck_builtins.h`, `test/errors_tc/unsafe_pointer_cast_out.goose`, `test/errors_tc/unsafe_pointer_safe_from_raw.goose`, `test/memory/shared_memory.goose`. Retain later combined shared/atomic/raw implementation: packed wrappers, aligned registry, range borrows, readonly/atomic views, inline atomics, qualified names, current diagnostics and expanded scalar tests. Preserve matching embedded runtime. Older raw-pointer branch must not remove shared-memory extensions.
- `397a0c9e (merge)` — `bench/shared_native/README.md`, `docs/design/const_if.md`, `docs/native_memory.md`, `src/ast.h`, `src/bce.h`, `src/builtins.h`, `src/codegen.h`, `src/codegen_builtins.h`, `src/codegen_types.h`, `src/parser.h`, `src/runtime/runtime.h`, `src/runtime/runtime_threads.h`, `src/runtime_inline.h`, `src/typecheck_expansion.h`, `src/typecheck_flow.h`, `test/const_if.py`, `test/errors_tc/shared_extern.goose`, `test/memory/native_config_definitions/main.goose`, `test/memory/runtime_shared_lifecycle.c`, `test/memory/shared_native_names.goose`, `test/native_config_definitions.py`, `test/run_tests.py`. Keep later combined implementation and tests: raw pointer type, atomic generation checks, packed ABI pop, gs_memmove, conditional else declarations, statement-valued const-if, editor bindings, transaction/mark tests, worker alias/alignment/lifecycle tests and benchmark evidence.
- `4d64db59 (merge)` — `docs/design/const_if_deferred_state.md`, `src/codegen.h`, `src/typecheck.h`, `src/typecheck_expansion.h`, `test/run_tests.py`. Keep first-write deferred journal, ownership/quarantine rules, oracle and work-count tests, detailed audit, and retained library/diagnostic fixes. Do not revert to earlier whole-state snapshots.


## Rebase repairs

- `7a7df1dd`: mark conditional struct and enum field braces as formatter lists.
  A valid multiline branch retained unequal indentation and omitted its trailing
  comma. The new golden test checks then/else fields and enum payload fields.
  The old binary fails the focused golden test for exactly that layout difference
  (`format-regression-before.log`, exit 1).
- `0e351131`: run the Bash completion probe in a temporary directory. The
  upstream test assumed the shared output directory held no names starting with
  `bu`; the fork creates `builder-return-alignment`, which is correctly returned
  as a completion. The same generated completion script fails the old exact
  expectation in the shared directory and passes in an isolated one
  (`completion-isolation.log`). Product completion behavior is unchanged.

## Validation

Logs are kept outside source under `/tmp/goose-upstream-rebase-evidence`.

- CMake 4.4.4, Ninja, GCC 14.2.0, Linux x86-64, Debug, all builtin packages.
  `cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS=all`
  and `cmake --build build --parallel 3`: passed (exit 0).
- Installed missing X11/SDL development dependencies and the Mesa Vulkan driver.
  The first configure skipped gfx; after installation, physics, gfx, audio and
  UI are built in. Clang 23.1.3 was already installed through mise; the tests use
  `mise exec clang@23.1.3` so its unconfigured global shim is not selected.
- All six embedded runtime files match `src/runtime/` byte for byte.
- Before repairs, `python3 test/run_tests.py --exe build/goose --profile baseline
  --cc native --require-clang --jobs 4 --gpu-jobs 1` completed with one failure:
  the Bash completion probe above. All 62 sample checks passed, as did the native
  example acceptance and bootstrap sections. Log: `test-preview.log`, exit 1.
- Formatter CLI/golden tests passed before the added regression. The original
  sweep verified 2,633 files, with 73 intentional parse-error skips. The new
  regression proves the missing list annotation that this sweep cannot detect.
- Native atomic backend checks passed for x86-64, i486 rejection and descriptor
  alignment. These are compile-only checks, not execution on i486.
- Post-repair build and complete suite: passed, exit 0, on frozen source
  `f411277c180a1e3b8de338414f422aa21bfa96eb`; version
  `v2026.3-375-gf411277c`, runtime `7cbdb0d79ed7`. The binary hash was checked
  unchanged after the run. Logs: `build-repaired.log`, `format-repaired.log`,
  `test-repaired.log`. All 62 sample checks passed. Native example acceptance,
  bootstrap, runtime lifecycle, packed alignment and library header checks passed.
- Expected limits: 45 fixture JIT runs and two sample JIT runs are unsupported
  by TinyCC; their native paths are tested. The Windows commit-limit test is not
  run on Linux; transparent-huge-page checks are skipped on this host.
- Dedicated pointer matrix on the pre-repair binary: 297 checks plus 580 alias
  checks passed under GCC/Clang, debug/release and ASan/UBSan. Log:
  `unsafe-preview.log`, exit 0. The two repairs change only formatter metadata
  and test setup; they do not change the native runtime or pointer codegen.

At the tested checkpoint, the rebased branch has 255 commits beyond upstream:
250 historical fork commits and five report/repair commits. The original 304
fork commits include repeated patch series and redundant integration merges.
Git coalesced 45 non-merge entries and nine merges. Of those 45 entries, 33
have exact stable patch-ID matches in the new history; three match original
duplicates whose rebased patches include conflict resolutions. The remaining
nine are older alternative patch versions whose final effects are retained.
Their affected-file comparison against original master shows the same later
implementations, plus the documented upstream and formatter changes. No manual
`rebase --skip` was used. Details: `range-diff.txt`, `duplicate-commits.json`.

## Review and performance limits

The GPT test-integration review found no additional defect. Astra found the
formatter issue above and no other confirmed defect in the changed compiler
paths. Both reviews were read-only. Astra checked the full formatter and changed
compiler code plus relevant callers; it did not inspect every unchanged line.
The Claude review was stopped without an assessment when Joshua's replacement
no-Claude instruction became available. No Claude verdict is used.

The upstream test audit removed 202 files; none had fork-only changes relative
to the merge-base. Native runtime and deferred-journal implementations remain
those of the fork. The formatter repair only records a token role when the
formatter requests roles; normal compilation allocates no role record, and
program code generation is unchanged. The completion repair changes test setup.
The upstream default of -O2 raises inline budgets relative to the fork's former
-O1 run default. This is an explicit adoption decision, not a new optimization
claim; compile time, memory, code size and runtime effects have not been measured
in this busy shared environment. Native tests exercise explicit O0/O2 paths.
No benchmark timing result is claimed.

## Phase 2

The landing gate cleared at 2026-10-26 05:50:49 UTC. Thread
`mcp:78c3887d-2ff5-4e85-b7cc-972ab9d31510` is complete. Its final report and
status file at `coordinate/goose-fix-landing` commit `7bd9ae00` confirm all
F1–F11 fixes landed and master/origin agreed.

- Pre-rebase master: `d4dd45a53c4311b97c3a5d55af60ff73ad98fedf`.
- Backup: `backup/master-pre-upstream-rebase-2026-10-26`, created in the main
  checkout, pushed and verified at that exact head before starting the rebase.
- Main checkout: `/home/dev/Projects/goose`.
- Rebase target: frozen upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`.
- Used `--rebase-merges --no-update-refs`. Phase 1 conflict resolutions were
  reused. Other branches were not rewritten.
- One new conflict, in F3 (`fa3cda44`, `src/lsp.h`): keep both the new
  call-hierarchy analysis-readiness check and upstream's formatting exemption.
  Formatting reads current text; call-hierarchy queries need current analysis.
- Applied the two tested repairs as `cee64a37` and `54cb8342`.
- Final master: `54cb8342bcaaacb4382e78cfeea47a8faa526b1b`.
- Final build: Debug with all builtin packages and `GOOSE_BUILD_LSP_TESTS=ON`,
  in `build-upstream-rebase`. Copied the existing fetched package caches into
  that build directory; physics `8eec2739fc75016c2e19ff633e668d20260c4e1a`,
  gfx/audio/UI `6cfa3dec2ef2a6cb19ee71548b38151094e947bd`.
- All six final embedded runtime files match their source headers.
- Final-master build: passed, exit 0. Binary version:
  `v2026.3-403-g54cb8342`, runtime `cbc7bf48175d`.
- Full baseline suite: passed, exit 0 (`tests.log`). This includes 1,298
  parse/roundtrip/type checks, 648 generated-C checks, 142 debug-runtime checks,
  736 TinyCC checks, 1,854 type-error checks, all native-example acceptance,
  bootstrap, language-reference and LSP checks, and 62 sample checks.
- CTest: `lsp_call_hierarchy` passed (`ctest.log`).
- Formatter golden/CLI checks, including the new regression: passed (`format.log`).
- Standalone process EOF/output regression: passed (`process-test.log`).
- All six POSIX shell-quoting cases: passed (`quote-test.log`).
- Pointer matrix: 297 checks plus 580 alias-effect checks passed under GCC/Clang
  and ASan/UBSan (`unsafe.log`).
- All seven recorded build/test exit files contain zero. The compiler and LSP
  test binary hashes matched their saved build records after testing. Master's
  tracked source and working tree stayed clean and unchanged during validation.
- Expected skips are the same as Phase 1: 45 unsupported fixture JIT runs, two
  unsupported sample JIT runs, Windows commit-limit, and unavailable transparent
  huge pages. Native paths passed. No native Windows or macOS run is claimed.
- Master push accepted with the explicit lease:
  `git push --force-with-lease=refs/heads/master:d4dd45a53c4311b97c3a5d55af60ff73ad98fedf origin refs/heads/master:refs/heads/master`.
- Local master, origin/master and the advertised remote master all equal
  `54cb8342bcaaacb4382e78cfeea47a8faa526b1b`. The advertised backup still equals
  `d4dd45a53c4311b97c3a5d55af60ff73ad98fedf`.
- Comparison of advertised origin heads before and after the push found no
  changes to any other existing branch. Those feature branches remain on
  their pre-rebase bases; this task did not restack them.

Phase 2 logs are under `/tmp/goose-upstream-rebase-evidence/phase2`.
Origin feature branches are unchanged and remain on their pre-rebase bases.

## Decision points for Joshua

1. Keep upstream's default `-O2` for runs as well as builds. The old fork run
   default was `-O1`; the inline budgets therefore change. Performance is not
   benchmarked here, and no speed or memory improvement is claimed.
2. Keep upstream's removal of the unreachable nested-function escape check,
   while retaining the fork's journaled capture write and deferred-state rules.
3. Keep fork native definitions, native/JIT work, shared and raw capabilities,
   bench tooling, and all const-if forms. Keep later fork repairs when older
   integration merges contain earlier versions.
4. Accept upstream's test audit. None of its 202 removed files had fork changes.
   Add the two rebase repairs for conditional-field formatting and completion
   test isolation; both have failure evidence from the old behavior.
5. Keep F3's call-hierarchy freshness rule together with upstream's formatting
   exemption. Formatting uses editor text; call hierarchy uses current analysis.
6. Preserve the merge-based integration history while letting Git coalesce
   redundant patch series and merges. The full pre-rebase history remains in
   the pushed backup. Existing origin feature branches have not been rebased.

This report is committed on `rebase/goose-upstream-preview`. Final master is
exactly the head that passed validation and was pushed; report updates stay on
this report branch.
