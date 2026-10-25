# Qualified completion verification

Verdict: **CONFIRMED**. Severity: medium.

Current local master is `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`, the same commit as the hunt baseline. The hunt report and checker came from `hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`. Finding 2 was read before verification.

## Check for a fix on another branch

The first check covered every local and remote-tracking branch ref in this repository that was not an ancestor of local master. No branch covers this exact defect. No remote fetch was made; this claim applies to refs present in the repository. See `branch_scan.json` for exact branch tips, source blob IDs, commit history, and relevant diffs.

The eight unmerged local branches have the same `src/lsp_features.h` blob as master: `9a8ac1944faaa04231bceb7f1bba2396774cc5f6`. The remote `origin/master` tip and its HEAD alias also have that blob. The two remote `codex/root-structs` refs have a different blob, but their changes only omit build-definition support. Their `NamespaceCompletions` path still passes the bare leaf as insertion text. No covering branch or fix commit was found.

## Source evidence

The product source used for the build is unchanged from master. `product_source.diff` is empty. `build_identity.json` records the source commit, build commands, compiler, source hash, executable hash, and the checker blob IDs.

1. `test/lsp/complete.goose:5` imports `helper`. `test/lsp/helper.goose:1` declares namespace `helper`, and line 4 declares `twice`. The completion site is in the main file outside that namespace.
2. `src/lsp_features.h:1841` computes the file namespace. Line 1843 calls `NamespaceCompletions` with `qualify=true` for a different nonempty namespace.
3. `src/lsp_features.h:1765` builds the qualified label `helper::twice`. Line 1767 passes the bare leaf `twice` as the insertion override. Lines 1768–1776 use the same pattern for other namespace declarations.
4. `Completions::Add` stores the override at lines 1718–1722. `Completions::Write` emits `insertText` at line 1742 when it differs from the label. The ordinary completion thus inserts `twice`, which does not identify the imported declaration from this scope.
5. For an explicit `helper::` prefix, `Completion` calls `NamespaceCompletions` with `qualify=false` at line 1940. Bare insertion is correct for that path.

## Focused executable check

A fresh build used one build job, GCC 14.2, `-O0 -g0`, and no built-in optional libraries. Build exit: 0. It was built at checkpoint `01ea2bc45626258a524ee3a2a67fa9b0f7e5a307`. That checkpoint adds only the copied checker and branch evidence; product source and fixtures equal master.

The checker copy is byte-for-byte identical to the hunt checker (Git blob `089ed115e7a126cff09eb81426b4517bfe36a059`). Run from this worktree:

```sh
python3 test/verify_f2_completion/check_completion.py --goose "$PWD/build-verify-f2/goose"
```

Actual output, also saved in `check.stdout`:

```text
label='helper::twice'; expected insertion='helper::twice'; actual='twice'; FAIL
label='twice'; expected insertion='twice'; actual='twice'; PASS
```

Checker exit: **1**, the expected failure when this defect is present. Standard error is empty. Positions are zero-based LSP positions: `(32, 8)` is the ordinary scope site on fixture line 33; `(35, 20)` follows `helper::` on fixture line 36. The checker uses `textEdit.newText`, then `insertText`, then the label to determine effective insertion.

This result comes from a fresh build of the recorded source. It does not depend on the hunt's prebuilt binary of unknown build commit. This check covers LSP response insertion text; no editor UI test was run.

## Review and limits

Claude Code was invoked with normal authentication, Opus, high effort, and read-only Read/Glob/Grep tools. It returned `You've hit your session limit · resets 9:30am (UTC)` and exit 1 without a source assessment. Its scope, stdout, stderr, and exit are saved as `claude_scope.txt`, `claude.stdout`, `claude.stderr`, and `claude.exit`. No independent Claude review was completed. The source trace and executable result above were checked directly in this thread.

No product fix, full test suite, benchmark, or timing test was run. No performance claim is made.

Verdict: **CONFIRMED**. Branch: `verify/goose-f2-completion`. Final head: the commit containing this report, available with `git rev-parse HEAD`.
