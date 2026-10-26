# Upstream filing audit

Status: audit in progress. No filing verdict is final at this checkpoint.

| FILE UPSTREAM set | Status |
| --- | --- |
| Pending | Source checks and clean-build reproductions are in progress. |

## Scope and source identity

- Date: 2026-10-26 UTC.
- Upstream: `https://github.com/aardappel/goose`, remote `upstream`.
- Upstream branch: `master`, fetched tip `a108677d300cb0e8bbb842c35a353abe67a20c6c`.
- Fork: `https://github.com/jtenner/goose`, remote `origin`.
- Fork audit start: `54cb8342bcaaacb4382e78cfeea47a8faa526b1b`.
- Finding source: `hunt/astra-goose-r1:BUG_HUNT_REPORT.md`; bug baseline `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
- Output branch: `audit/goose-upstream-filings`.

This audit judges each reported bug, including fixes already on fork master.
It changes no product code, files nothing on GitHub, and pushes nothing.
The detached upstream checkout and build evidence are under
`/tmp/goose-upstream-audit-20261026/`.

Each finding gets a source trace, a focused reproduction where possible,
and a product-only `git apply --check`. Several fix branches contain earlier
fixes, so branch-wide diffs are excluded. This audit makes no performance or
memory claim. The T3 Codex provider probe and delegation failed before child
work started. Native Codex workers perform the independent source checks.
No Claude process is used, in accord with the standing rule.

## F1

Pending.

## F2

Pending.

## F3

Pending.

## F4

Pending.

## F5

Pending.

## F6

Pending.

## F7 — Invalid UTF-8 continuation bytes

The fork baseline and upstream use the same `each_utf8` body in `stdlib/std.goose:1369–1391`. At line 1377, the two-byte branch checks the lead byte and length but does not check the continuation byte. The three- and four-byte branches repeat this pattern. The upstream API promises replacement code point `0xFFFD` for malformed bytes (`docs/stdlib.md:368`). The product patch from `4f9327d5` passes `git apply --check`. Execution is pending.

## F8 — Carriage return removed at EOF

The reported fork code is also upstream at `src/runtime/runtime_os.h:415–428`. Line 424 removes a trailing CR whether the loop stopped at newline or EOF. The contract at `docs/stdlib.md:675–677` removes CR only before a newline. The fork-only native memory functions elsewhere in this header do not affect this finding. The product patch from `cee48008` passes `git apply --check`. Execution is pending.

## F9 — Fixed decimal formatting changes an exact integer

The fork baseline and upstream use the same `format_flt` body at `stdlib/std.goose:1053–1074`. Line 1067 adds `0.5` to the scaled value before the integer cast. At `4503599627370497.0`, this changes an exact integer to the next even integer. The contract promises fixed decimals rounded half up (`docs/stdlib.md:352`). The product patch from `2f6321a7` passes `git apply --check`. Execution is pending.

## F10 — Child stdin remains open during output wait

**FILE UPSTREAM. Prefer a narrow pull request.**

The buggy fork and upstream `src/process.cpp` and `src/process.h` are
byte-identical at the hunt baseline. Upstream `src/process.cpp:61` reads output
before line 68 joins the child. `third_party/subprocess/subprocess.h:1758`
retains the parent's stdin writer; lines 1939–1942 close it during join.
A child that waits for EOF cannot finish, so the parent cannot reach join.
`RunProcess` has no input payload (`src/process.h:17–22`). Tool wrappers can
reach it through `ToolVersion`, `Build::Run`, and `RunGit`.

A fresh external C++ driver linked unchanged upstream `process.cpp` and
`progress.cpp`. The child that does not read stdin returned its expected status
23 and five output bytes. A child that reads stdin before output reached its
independent watchdog: status 124, zero bytes, expected three bytes. A child that
writes 512 KiB before reading stdin also reached its watchdog: status 124,
524288 bytes, expected 524291. Each failing driver exited 1. The watchdog is a
failure bound, not a speed measurement. PID checks confirmed that no child
remained after any run.

Run: `python3 /tmp/goose-upstream-audit-20261026/process/check.py`.
The driver, commands, raw stdout/stderr, exit status, source snapshots and hashes
are retained beside that script. The aggregate check exits 1 while these bugs
are present. The tests cover Linux x86_64; Windows and macOS were not run.

The isolated product patch from `fbe45cb6` closes and clears the unused input
stream before reading output. It passes `git apply --check` against upstream.
Use that product change and port the focused EOF regression tests from
`fix/goose-f10-process-stdin`; do not use its whole branch diff. The proposed
fixed code was not executed in this audit.

## F11 — Printed commands do not quote literal wildcards

**FILE UPSTREAM. Prefer a separate narrow pull request.**

The same buggy code exists in upstream `src/process.cpp:240–242`. Its
quote-trigger set omits `*`, `?`, and `[`. The contract at
`src/process.h:58–59` requires a shell to read the text back as the same
arguments. `src/build.h:77–79` uses this text for verbose and dry-run output;
direct execution still passes an argument vector.

The fresh upstream formatter emitted `set -- *.c`, `set -- ?.c`, and
`set -- [ab].c`. With only `a.c` and `b.c` in the fixture directory,
`/bin/sh` expanded each to two arguments. Each expected one literal argument.
The controls `plain.c`, `two words.c`, and an empty argument all passed.
Formatter and shell processes exited 0; the exact argument comparisons failed.
The combined process checker above retains NUL-delimited output and parsed
arguments. This run used Dash on Linux, not every supported shell or platform.

The isolated product patch from `47f3be78` adds `*?[` to the quote-trigger set
and passes `git apply --check`. Use a separate upstream PR with the focused
round-trip regression test from `fix/goose-f11-process-quote`. Do not include
inherited F10 changes. The proposed fixed code was not executed in this audit;
these tests establish the wildcard defect, not full quoting correctness for
all inputs.

