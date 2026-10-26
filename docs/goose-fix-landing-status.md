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
| F4 | `fix/goose-f4-tre-arg` | `af4b7e12` | VERIFIED; LANDED | `08431b93ee30e8f1407a797bc17899f2d9f71f94` | Confirmed origin/master `08431b93ee30e8f1407a797bc17899f2d9f71f94` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F4/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F4`. Performance deferred. |
| F5 | `fix/goose-f5-tre-accum` | `a754fbec` | VERIFIED; LANDED | `c9243c9b1acc0da2d42573964f4e641318eaf1f8` | Confirmed origin/master `c9243c9b1acc0da2d42573964f4e641318eaf1f8` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F5/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F5`. Performance deferred. |
| F6 | `fix/goose-f6-f32-cast` | `4b8c8606` | VERIFIED; LANDED | `34db3863d986d7a287e60527581c32584c951a3b` | Confirmed origin/master `34db3863d986d7a287e60527581c32584c951a3b` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F6/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F6`. Performance deferred. |
| F7 | `fix/goose-f7-utf8` | `1ba8dd2f` | VERIFIED; LANDED | `4f9327d52ccd05f215bc19e7869e02d025c866e8` | Confirmed origin/master `4f9327d52ccd05f215bc19e7869e02d025c866e8` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F7/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F7`. Performance deferred. |
| F8 | `fix/goose-f8-cr-eof` | `bae69079` | VERIFIED; LANDED | `cee48008ca847cd0a3d5bc964ee5c597655559af` | Confirmed origin/master `cee48008ca847cd0a3d5bc964ee5c597655559af` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F8/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F8`. Performance deferred. |
| F9 | `fix/goose-f9-float-format` | `9077bc54` | VERIFIED; LANDED | `2f6321a7e562125181e3868b25a6dbf0f0bc7242` | Confirmed origin/master `2f6321a7e562125181e3868b25a6dbf0f0bc7242` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F9/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F9`. Performance deferred. |
| F10 | `fix/goose-f10-process-stdin` | `e24288a1` | VERIFIED; LANDED | `4e902554e79e1aff11a666c5d0c3170f0d3fff1a` | Confirmed origin/master `4e902554e79e1aff11a666c5d0c3170f0d3fff1a` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F10/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F10`. Performance deferred. |
| F11 | `fix/goose-f11-process-quote` | `ae5bec66` | VERIFIED; LANDED | `d4dd45a53c4311b97c3a5d55af60ff73ad98fedf` | Confirmed origin/master `d4dd45a53c4311b97c3a5d55af60ff73ad98fedf` | Focused rebased checks passed; `/tmp/goose-fix-landing-evidence/F11/report.md`; landing logs `/tmp/goose-fix-landing-evidence/landing/F11`. Performance deferred. |

## Verification progress

All eleven independent worker verdicts are VERIFIED. Each worker reproduced the stated defect on frozen master `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6`, tested the full supplied fix series on that base, and passed its focused checks and relevant package/category suite. Reports are under `/tmp/goose-fix-landing-evidence/F1/` through `F11/`.

Landing checks use the rebased source and a compiler rebuilt from its exact commit. F11's focused check also builds the committed process sources directly. The item table records completed pushes; VERIFIED items without a landing commit remain queued.

Performance measurements are deferred by the user. Hot paths are identified in each worker report. Claude review is excluded by the current standing order and is not a gate or evidence for any verdict.

Evidence root: `/tmp/goose-fix-landing-evidence/`; rebased build/test/push records: `/tmp/goose-fix-landing-evidence/landing/`.

## Performance scope and combined checks

Performance tuning is deferred by the user. F1, F4, F5, and F6 change compiler optimization paths. F7 changes the UTF-8 decoding loop; F8 changes completed-line input handling; F9 changes fixed-decimal formatting. F2 and F3 change LSP request paths. F10 changes process setup, and F11 changes printed command formatting. Each worker report describes shared callers and allocation effects; no speed or memory gain is claimed.

F5 was tested after F4 landed. The F5 abandoned-accumulator checks and the F4 argument-snapshot checks both passed on the same rebuilt F5 compiler before its push. Combined records are under `landing/F5/combined-f4.*` in the evidence root.

## Final audit

All eleven items are LANDED and each push was confirmed. Final local master, origin/master, and the advertised remote head agree at `d4dd45a53c4311b97c3a5d55af60ff73ad98fedf`. All eleven landed commits are ancestors of this head. The master and landing source worktrees are clean; the final compiler binary hash matches its saved build record. Original fix heads remain reachable through the retained `backup/goose-fix-landing/F1-20261026` through `F11-20261026` refs.

The shared-file checks also passed before pushing: F4 on F5, F7 on F9, and F10 on F11. Their combined logs are in the corresponding landing item directory. Final audit commands and results: `/tmp/goose-fix-landing-evidence/landing/final-audit/`. No item was parked or failed. Performance measurement remains deferred. No excluded bench branch or worktree was changed by this landing worker.
