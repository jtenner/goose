# Finding 3 verification

CONFIRMED. Both call-hierarchy methods can return the old call graph after
`textDocument/didChange`. No covering fix was found on an unlanded branch.
No product file was changed.

## Source and branch scope

The finding was read first from `BUG_HUNT_REPORT.md` on
`hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.
The report baseline and current local `master` are both
`ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.

Before execution, the branch audit checked all stored local and remote branch
references. The saved set contains 42 references with two versions of the LSP
files. Both versions exclude the call-hierarchy methods from settlement. Their
differences concern compiler definitions and constant-condition indexing.
Full history and patch searches found no alternate fix in these references.
See [the reference snapshot](evidence/branch-refs.txt),
[file identities](evidence/branch-lsp-identities.json),
[history patches](evidence/unlanded-lsp-history.patch), and
[settlement patch search](evidence/unlanded-settlement-search.txt).

Stored `origin/master` is `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6`.
Its five LSP files are identical to local `master`. The executable check used
local `master`, not the full `origin/master` tree. No fetch was performed; the
branch result covers the stored references, not unpublished or unfetched work.
This thread did not fetch. Another task later updated `upstream/master` from
`94cc64daeabcae6f072dc1fe2b864acda5a001bc` to
`e76d5c9f7f0a17d83c12a405fbb2513094d03985`. Its added LSP change raises the
analyzer's optimization level from 1 to 2. It changes none of the settlement,
retained-analysis, or call-hierarchy paths. Source indexes are built before
that optimizer call. This third LSP source version also has no covering fix.
See the [final audit](evidence/final-branch-audit.txt) and
[added upstream diff](evidence/upstream-refresh-lsp.diff).

## Source trace

1. `Server::Handle` calls `Workspace::Change` for `didChange`
   (`src/lsp.h:160–164`). `Change` saves the new buffer and calls `Touch`
   (`src/lsp_workspace.h:204–210`). `Touch` and `Dirty` mark the root dirty;
   they keep its previous analysis (`src/lsp_workspace.h:185–197`).
2. `Transport::Pop` returns a message when the queue is not empty, even if
   analysis is due (`src/lsp_rpc.h:141–153`). `Server::Run` continues after
   `Handle`; it calls `AnalyzeDue` only when no message was returned
   (`src/lsp.h:228–233`). A change and the following requests can therefore
   run together before background analysis. This does not depend on elapsed
   time or the debounce duration.
3. `AsksAboutDocuments` returns false for `callHierarchy/incomingCalls` and
   `callHierarchy/outgoingCalls` (`src/lsp.h:117`). Thus the settlement gate
   at line 137 is skipped. The handlers at lines 201–204 call the features
   directly. Neither method has a configured refresh path.
4. `FnOfItem` calls `Workspace::Locate` (`src/lsp_features.h:1424`). `Locate`
   reads the retained analysis without a dirty-state check
   (`src/lsp_workspace.h:341–352`). Outgoing calls reads its stored
   occurrences; incoming calls reads stored references
   (`src/lsp_features.h:1473–1511`). Neither path settles the change.

Request cancellation would return an error, not this successful stale reply.
Analysis cancellation keeps the old analysis and does not prevent the case.
The test uses valid source in both versions, so retaining old analysis after
a failed parse is not involved.

## Focused execution

The hunt branch has no executable checker for Finding 3. This branch adds
[a focused checker](README.md). It includes unchanged `src/main.cpp`, renames
only its command-line entry point, and uses the compiler's normal build
dependencies. The real `Server::Handle`, parser, type checker, workspace, and
feature code execute. No mock analysis or product patch is used.

The fresh build used GCC 14.2.0, C++20, `-O0 -g0`, and one build job.
Configuration, compilation, and the driver exited 0. The checker exited 1,
its documented result for a detected defect. The executable SHA-256 is
`ac3be65e47018f25fb4b9c145d8d8afb8cb51e99f349c6d71ef35dade2235840`.
See [build identity](evidence/build-identity.json),
[compile commands](evidence/compile-commands.json), and
[build output](evidence/build.stdout).

The driver first analyzes this buffer:

```goose
fn a() -> i64 { 1 }
fn b() -> i64 { 2 }
fn caller() -> i64 { a() }
```

It saves real prepared items for all three functions. It then sends
`didChange`, replacing only `a()` in `caller` with `b()`. All names and
positions stay fixed. Next, it calls the hierarchy handlers before any
background analysis. Finally, it sends `prepareCallHierarchy`, which settles
the change, and repeats the queries with the same saved items.

The [checker output](evidence/check.stdout) is:

```text
Order: outgoing(caller), incoming(a), incoming(b)
Initial buffer calls a(): [['a'], ['caller'], []]
Changed buffer calls b(): [['a'], ['caller'], []]; expected [['b'], [], ['caller']]
After document settlement: [['b'], [], ['caller']]
CONFIRMED: both call-hierarchy methods returned the old graph
```

Both analyses published empty diagnostics. After the hierarchy requests,
the root remained dirty and retained its analysis. After the document request,
the root was clean and had a replacement analysis. The same saved items then
returned the correct graph. These controls rule out a failed analysis, invalid
item positions, and a stale prepared item as the cause. See
[driver state](evidence/driver.stderr), [decoded messages](evidence/messages.json),
and [raw protocol bytes](evidence/rpc.stdout).

## Independent review and limits

A GPT-6.1-Sol agent with high reasoning checked branch coverage. Claude Code
Opus with high effort independently checked the source path and test design,
with read-only tools and normal authentication. It confirmed the source
defect. Its [report](evidence/review-source.stdout) lists the source sections
it read and the evidence it did not read. It found a test error path that
could use exit 1 for an unexpected Python exception. The checker now catches
ordinary exceptions and uses exit 2 for an inconclusive result. The focused
check was run again and gave the same confirmed result.

Claude's [follow-up review](evidence/review-execution.stdout) also inspected
the final build hook, checker, and raw execution evidence. It agreed that the
run supports the finding. It raised two evidence-record concerns: an old test
checkpoint label, and the protocol line ends in Git. The label now identifies
the working test checkpoint. The final test files match that commit byte for
byte. All recorded hashes match the current files, including the executable.
A test-local Git attribute preserves the protocol's exact CRLF frame headers.
The staged protocol file was compared with the captured bytes. See the
[integrity record](evidence/integrity-check.txt). No additional execution was
needed for these metadata corrections. The final branch-reference check
included the additional upstream source version described above.

Two initial test-wrapper configure attempts failed because of the source-root
assumption in the compiler's build files. The test now uses a CMake project
hook from the repository root. The first compile also found a test helper name
conflict; the helper was renamed. The initial failure logs are retained. The
successful build and execution used the corrected test files.

This is a fixed sequence through real handlers, not a stdin transport stress
test. The source trace establishes that production can use this queue order.
It tests one open-file root and stable item positions. It does not measure how
often a particular editor produces this order. No full test suite, benchmark,
sleep-based test, or timing measurement was run. The hunt report's prebuilt
binary was not used.

## Checkpoints

- `504586e466ce69398d90ec6e505e83ec04fe45e1`: initial focused test.
- `e5a633fb20be038d55a86afae68c2f6a2a3559bc`: working test and execution evidence.
  The final report commit also records the build identity files excluded by
  the repository's `build-*` ignore rule and preserves raw protocol line ends.

Verdict: CONFIRMED.
Branch: `verify/goose-f3-call-hierarchy`.
Execution evidence checkpoint: `e5a633fb20be038d55a86afae68c2f6a2a3559bc`.
The delivery reply gives the final branch head, which also contains this report.
