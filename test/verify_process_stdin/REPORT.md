# Process stdin verification

Verdict: **CONFIRMED**, medium severity, at `src/process.cpp:61`.

No fetched unlanded branch covers this defect. The branch audit was done before
the focused check. Every local and remote branch tip has the same blobs for
`src/process.cpp`, `src/process.h`, and `third_party/subprocess/subprocess.h`.
The source history for those paths has no later fix. Raw branch names, commit
IDs, and blob IDs are in `evidence/branch_audit.txt`. The scan includes all
`refs/heads` and `refs/remotes` after `git fetch --all --no-tags`; it does not
claim coverage of private refs that this repository has not fetched.

## Source identity

- Hunt report: finding 10 in `hunt/astra-goose-r1:BUG_HUNT_REPORT.md`.
- Hunt branch tip: `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.
- Hunt baseline and current local master:
  `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
- Refreshed origin/master: `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6`.
- Test checkpoint: `dea32479` on `verify/goose-f10-process-stdin`.

Local master is behind origin/master. Both were checked. The three process
files and all six product inputs to the focused build have the same hashes on
both versions. The logs record the build command, compiler version, source
hashes, and results. No old prebuilt Goose binary was used.

## Source trace

The trace holds on both tested master versions. It requires successful process
creation, no external interruption, and a child that keeps stdout open while it
waits for stdin data or EOF before it writes output. A tool wrapper that reads
stdin to EOF before it prints its version is one trigger. This is a possible
failure; it does not imply that all tools read stdin.

1. `RunProcess` has no input argument and never writes stdin. Its options at
   `src/process.cpp:42` include `enable_async` but omit `enable_async_no_wait`.
2. `subprocess_create_ex` creates fresh stdin and stdout pipes at
   `third_party/subprocess/subprocess.h:1418` and `:1424`. The child file actions
   close its stdin writer at `:1624`, map its stdin reader to fd 0 at `:1636`,
   and map its stdout writer to fd 1 at `:1659`. Combined stderr maps to stdout
   at `:1671`. These actions affect the child, not the parent.
3. The parent closes its stdin reader at `:1755`, retains the writer in
   `stdin_file` at `:1758`, and sets the local fd slot to -1 at `:1764`. Thus
   successful-create cleanup does not close that retained writer. The parent
   closes its stdout writer at `:1767` and retains its stdout reader at `:1770`.
   Close-on-exec on the parent stdin writer does not close it in the parent:
   only the child executes a new image.
4. `async_no_wait` is false under these options (`:1399`). Only the separate
   no-wait option enables `O_NONBLOCK` (`:1779`). The word "async" does not make
   this read nonblocking. `subprocess_read_stdout` calls `read` at `:2078`.
5. `RunProcess` calls that output read at `src/process.cpp:61`. A child that
   has not printed anything but keeps its output writer open gives the parent
   neither output data nor output EOF. The parent blocks in `read`.
6. The child's stdin pipe is empty, but the parent still has its writer open.
   The child therefore gets neither input data nor stdin EOF. It waits for
   input while retaining its output writer. Parent and child now each wait
   for an action that the other cannot reach.
7. `subprocess_join` closes `stdin_file` at `:1939` before its `waitpid` at
   `:1945`. However, `RunProcess` reaches join only after the output loop ends,
   at `src/process.cpp:68`. Destroy is later still, at `:69`. Neither can break
   this wait cycle. The local process object is not exposed to callers.

`src/toolchain.h:162` and `:322` call this wrapper for tool version queries.
`src/build.h:93` calls it for build commands. The trace applies to a configured
tool or wrapper that waits for stdin before it writes output. Combining stdout
and stderr prevents a different pipe-fill problem; it does not resolve this one.
The POSIX spawn path is sufficient to confirm the finding. The fork path also
maps stdin then closes its writer in the child (`subprocess.h:1487` and `:1508`),
and shares the same retained parent writer. No Windows execution is claimed.

## Focused check

There is no stdin checker in the hunt branch, so this branch adds the smallest
native check used here. Run:

```sh
python3 test/verify_process_stdin/run_check.py
```

The runner compiles the real `src/process.cpp` and vendored subprocess library
with GCC 14.2.0 at `-O0`. It does not build the full compiler. Linux ELF link
wrappers replace process creation, pipe reads, and process waits. Real pipes,
`fdopen`, the library cleanup, and `fcntl` checks record descriptor state.
The fork wrapper refuses that backend. The kill wrapper refuses all signals,
including library error cleanup for the fake process ID. The checker requires
open standard descriptors and checks pipe identity with fstat. Progress
functions are test stubs; no progress thread is started. No child, blocking pipe read, or real process wait
occurs. The original product source is not edited.

At the first output read the checker records whether the stdin writer is open
and whether the output descriptor is blocking. It then returns synthetic EOF
so the real wrapper can reach join. That EOF is a test mechanism, not a result
from a child. Before the intercepted wait, the control checks that real join
has closed stdin. The checker exits 1 when the open writer and blocking output
reader are both present at the first read. Exit 2 means a harness assumption
failed; it is not a confirmed defect.

Both local master and a source copy exported from the exact origin/master
commit built successfully and produced:

```text
spawn: intercepted; no child started
first stdout read: stdin writer OPEN; output descriptor BLOCKING
read: intercepted; return synthetic EOF without reading a pipe
join wait: intercepted; stdin writer CLOSED
control: real join closes stdin before intercepted wait: PASS
unused stdin closed before blocking output read: FAIL (defect present)
CHECK EXIT 1
```

Raw records: `evidence/local_master_check.txt`, `evidence/local_master_check.exit`,
`evidence/origin_master_check.txt`, and `evidence/origin_master_check.exit`.
The focused check confirms the live descriptor state and call order in a
current build. The source trace proves what a real child would wait for; a
real child was not run. The synthetic spawn does not execute the child file
actions, so their effect is established by source inspection.

## Checkpoints and limits

Checkpoint `dea32479` stores the test and initial branch audit. Checkpoint
`6611dcae` stores the initial two build results and source assessment. The final
checkpoint stores the review record, test guards, and repeated build results.
`evidence/process_history.txt` records the process source history across refs.

Claude Code completed an independent source review from this repository root
with normal authentication, model `opus`, effort `high`, tools `Read,Glob,Grep`,
disallowed tools `mcp__*`, and permission mode `dontAsk`. No shell, edits, tests,
or child execution were allowed. Its exit status is 0 and its stdout contains
a source assessment, not just a completion message. It confirms the stdin wait
cycle and accepts the checker as supporting evidence for the parent descriptor
state. I checked its pipe, async flag, and join claims against source.

The reviewer found that library failure cleanup could call real kill on the
fake PID. Source at `subprocess.h:1845` confirms that hazard. The final checker
blocks kill, checks standard descriptors, and compares pipe identity. Both
focused builds were repeated after these test-only changes and gave the same
result. No product fix was made.

The review read process.cpp and process.h, relevant POSIX and Windows subprocess
paths, caller paths, and the focused checker. It did not independently execute
the check, validate branch identities, or inspect the raw build outputs. Some
Windows type declarations and unrelated support headers were not read. The
raw review lists all reported limits. No reads were denied and no authentication
failure occurred. The original packet and stdout/stderr/exit status were saved
under the path in `evidence/claude_packet_path.txt`; copies are committed in
`evidence/claude_review/`. Its diff is the original checkpoint packet; the report
in that diff was a scope record before test results, not a prior verdict.
No second review of the small test guard changes was requested or claimed.

Verification only: no product fix, hang test, full suite, benchmark, or timing
test. No performance or memory claim is made. The focused native check covers
Linux; native Windows and macOS behavior was not executed.

Verdict: **CONFIRMED**.
Branch: `verify/goose-f10-process-stdin`.
Head commit: the final handoff gives the exact report commit; a committed report
cannot contain its own commit hash.
