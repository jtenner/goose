# Finding 7 verification

Scope: verify only invalid UTF-8 continuation handling. Do not change product code.

Master and reviewed baseline: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
Hunt report and checker source: `hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.
The fixture is copied unchanged from the hunt branch. The focused Python checker omits the unrelated formatting and line-input checks.

## Branch check

`branch_scan.json` records every local and remote-tracking branch ref before execution. All unmerged tips have the same `each_utf8` body as master. No commit outside master in these refs changes `stdlib/std.goose`, as checked with `git log --all --not ad75c5af7afdd589a9ba215e9e04ac9b01f24505 -- stdlib/std.goose`. No covering fix was found. This check covers repository refs; no network fetch was made.

## Execution plan

Build the unchanged master source with one job, no built-in packages, and C++ flags `-O0 -g0`. Run only `check_utf8.py` with the resulting compiler. The test imports this worktree's standard library through `--stdlib`. A return code of 1 is expected if the defect is present.

No full suite, benchmark, or timing test is in scope. Build and test results will be added in a later checkpoint.
