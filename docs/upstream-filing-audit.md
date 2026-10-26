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

## F7

Pending.

## F8

Pending.

## F9

Pending.

## F10

Pending.

## F11

Pending.

