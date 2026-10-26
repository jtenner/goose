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

Phase 2 has not started. Master is unchanged by this task.
The initial landing status on `coordinate/goose-fix-landing` reports F1–F11
in progress. The short thread ID `mcp:78c3887d` returned `thread_not_found`;
the full thread ID is being located. Phase 2 requires the final landing report
and status file, plus a pushed backup of the final master head.

## Conflicts and decisions

Pending trial rebase.

## Validation

Pending build, test suite, and bundled samples. Logs are kept outside source
under `/tmp/goose-upstream-rebase-evidence`.

## Phase 2

Pending gate and successful Phase 1. Origin feature branches will stay unchanged;
after Phase 2 they will still use the pre-rebase base.
