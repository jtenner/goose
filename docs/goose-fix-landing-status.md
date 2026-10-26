# Goose fix landing status

Updated: 2026-10-26 UTC. Coordinator: `coordinate/goose-fix-landing`.

## Base and rules

Fetched origin. Local master `ad75c5af7afdd589a9ba215e9e04ac9b01f24505` was an ancestor of origin/master `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6` (0 local-only, 112 remote-only commits). Local master and this coordinator were fast-forwarded to origin/master. This is the frozen verification base.

Land one item at a time in F1–F11 order after VERIFIED, rebase onto current master, rerun focused tests, merge, push, and confirm remote head. FAILED items do not land. Performance measurements are deferred by user instruction; record hot paths. Excluded bench branches/worktrees must not be changed.

T3 Codex delegation failed before task creation (provider unavailable; app-server probe exit 1). Native GPT-6.1-Sol/high workers are the fallback. Claude reviews were dropped by Joshua’s standing order; no Claude review is required or used for a landing verdict. At most eight workers at once.

## Items

| Item | Branch | Supplied head | Worker verdict | Landing commit | Push confirmation | Evidence / reason |
|---|---|---|---|---|---|---|
| F1 | `fix/goose-f1-reassoc-discard` | `af59edeb` | VERIFIED; LANDED | `54ffd16a3aa4c7e0c0c1389980079983b5ba59f5` | Confirmed origin/master `54ffd16a3aa4c7e0c0c1389980079983b5ba59f5` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F1/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F1`. Performance deferred. |
| F2 | `fix/goose-f2-completion-name` | `7d312ae6` | VERIFIED; LANDED | `a79f8364d1f31436de2276efcda68b46f989e09f` | Confirmed origin/master `a79f8364d1f31436de2276efcda68b46f989e09f` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F2/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F2`. Performance deferred. |
| F3 | `fix/goose-f3-call-hierarchy-stale` | `3591b067` | VERIFIED; LANDED | `fa3cda44de40781fe12822269d7e15579a1c570e` | Confirmed origin/master `fa3cda44de40781fe12822269d7e15579a1c570e` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F3/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F3`. Performance deferred. |
| F4 | `fix/goose-f4-tre-arg` | `af4b7e12` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F4/report.md` |
| F5 | `fix/goose-f5-tre-accum` | `a754fbec` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F5/report.md` |
| F6 | `fix/goose-f6-f32-cast` | `4b8c8606` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F6/report.md` |
| F7 | `fix/goose-f7-utf8` | `1ba8dd2f` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F7/report.md` |
| F8 | `fix/goose-f8-cr-eof` | `bae69079` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F8/report.md` |
| F9 | `fix/goose-f9-float-format` | `9077bc54` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F9/report.md` |
| F10 | `fix/goose-f10-process-stdin` | `e24288a1` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F10/report.md` |
| F11 | `fix/goose-f11-process-quote` | `ae5bec66` | VERIFIED | — | Pending numbered landing | `/tmp/goose-fix-landing-evidence/F11/report.md` |

## Verification progress

- F2: fresh current-master binary reproduces wrong qualified insertion; explicit-prefix control passes. Fixed build pending.
- F3: all four stale-graph protocol cases fail on current master and pass on the full-series candidate; full LSP suite passes on both. Branch C++ regression pending.
- F4: current master reproduces argument snapshot error through TinyCC and native C. Fixed build pending.
- F10: current master reaches watchdog exit 124; fixed process test passes stdin-first and large-output controls. Caller suite pending; Claude review requirement removed by Joshua’s order.

Evidence root: `/tmp/goose-fix-landing-evidence/`. Each worker has a numbered subdirectory and must supply a final report. Partial results are not VERIFIED verdicts.
