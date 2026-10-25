Finding 8: Line input removes a carriage return at EOF

The focused check confirms data loss at `src/runtime/runtime_os.h:424` on
current local master, `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`. This is also
the hunt report's reviewed baseline. The hunt branch inspected was
`hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.

Before execution, the branch audit checked all local and remote-tracking
refs in this repository. All 18 refs not merged into master have the same
`gs_os_read_line` function and `stdlib/os.goose` wrapper as master. None
contains a fix for this defect. The two `codex/root-structs` remote refs
change other runtime code; they leave this function, its builder append
helper, and wrapper unchanged. The exact refs, commits, function hash,
and changed runtime paths are in `evidence/refs.json`. No remote fetch
was done; this statement covers refs present in the repository.

A final audit covers 22 unmerged refs, including verification branches
that advanced during this work. All match master's line reader, embedded
line reader, builder helper header, and OS wrapper. It also checks that
each embedded function matches its branch's runtime header. Those results
are in `evidence/refs-final.json`. The embedded function in current master
matches the tested function exactly (`evidence/embedded-read-line.txt`).

Commit `25da1eda3b2d18f41853281bb2b4bc1217326c35` is an earlier, different
CR fix already in master. It protects bytes already in the output builder
by checking the starting length. It does not require a consumed newline.
Its test, `test/runtime_io.py`, checks an existing CR and CRLF input,
but does not check CR at EOF.

The source trace is direct:

- `stdlib/os.goose:33` binds `read_line` to `gs_os_read_line`.
- `docs/stdlib.md:618` describes removal of CR before a newline. The
  comment at `src/runtime/runtime_os.h:413` states the same rule.
- Lines 419–423 append `a`, `b`, and CR, then stop with `c == EOF`.
- Line 424 checks only that the function appended a final CR. It does
  not check `c == '\n'`. Lines 425–426 decrease both the length and stack
  top. Thus the result loses byte 13 even though no newline was read.
- The next call returns false at line 417.

Reproduce with:

```sh
python3 test/verify_cr_eof/check_cr_eof.py --ref master
```

This checker extracts five runtime headers from the resolved master
commit and builds `read_line.c` with GCC 14.2.0 on Linux x86_64. It uses
the real runtime types, append helper, and line reader. A 4096-byte buffer
holds the small inputs; each call checks agreement between length and
stack top. It does not copy or change the line-reader implementation.
The source hashes, harness hash, executable hash, build command, and raw
results are in `evidence/focused.stdout`. The compiler exits 0 with no
diagnostics. The checker exits 1 because two contract checks fail:

- Input `ab\r` at EOF: expected `true, 97, 98, 13, false`; actual
  `true, 97, 98, false`.
- Input `\r` at EOF: expected `true, 13, false`; actual `true, false`.
- All six controls pass: CRLF, LF, plain EOF, empty EOF, empty CRLF,
  and an existing CR followed by an empty LF line.

This avoids the hunt report's prebuilt binary with an unknown build
commit. It is a focused build of current runtime source, not a new build
of the full Goose compiler. It does not test Goose code generation or
Windows/macOS execution. No product code changed. No full suite,
benchmark, or timing measurement ran. No performance claim is made.

The test and branch audit were committed in checkpoint
`b8e051a4a4e170e25ae2e6a9950f36f62b6ab8f3`.
The raw focused results were committed in checkpoint
`e5cde68c5959cb2133b72728213af401b067b386`.
The independent review and final audit were committed in checkpoint
`72938d2b886acd8520ec8c641866338890c3b0ef`.

Claude Code independently confirms the defect and finds no covering fix
in the recorded refs. It ran from this repository root with normal
authentication, model `opus`, effort `high`, tools `Read,Glob,Grep`,
MCP tools denied, and permission mode `dontAsk`. It returned exit 0 and
an assessment after reading all 18 packet inputs and relevant source in
the worktree. No authentication failure or denied required read was
reported. It did not execute the test. The brief, stdout, stderr, and
exit status are saved in `evidence/`.

Its source and output findings were checked independently. The final
audit closes its concern about branch embedded-runtime copies. The
committed harness hash matches the executed source (`evidence/provenance.json`).
Its other limits remain: the check does not cover multiline input or all
CR placements, and it does not check buffer bytes again after the false
return. Those gaps do not affect the two observed EOF failures. The
review packet used source excerpts; Claude read additional source in
the worktree. No performance assessment was requested or made.

Verdict: CONFIRMED.
Branch: `verify/goose-f8-cr-eof`.
Evidence head commit: `72938d2b886acd8520ec8c641866338890c3b0ef`.
The final response records the report commit's exact head SHA.
