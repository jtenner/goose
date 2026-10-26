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

## F10

Pending.

## F11

Pending.

