# Finding 11 verification

Verdict: **CONFIRMED**. No audited branch already fixes this defect.

## Source identity and branch check

- Hunt baseline and local `master`: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
- Current `origin/master`, after `git fetch --all`: `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6`.
- Current `upstream/master`: `e76d5c9f7f0a17d83c12a405fbb2513094d03985`.
- The baseline-to-origin and baseline-to-upstream diffs for `src/process.cpp`
  and `src/process.h` are empty.

Before the test ran, all 42 local and fetched remote branch refs were checked.
All contain the same `CommandLineText` function, with SHA-256
`190ef2987aa9ec3c9997948cb6982fef40a829d0d87d2e3a07f89488a4244b2c`.
The full ref list and function text are in `evidence/branch-audit.json`.
Thus no unlanded branch in this repo covers the exact defect.

A separate GPT-6.1-Sol reviewer, with high reasoning, also checked tags,
saved T3 checkpoints, and file history. The review is saved in
`evidence/gpt-branch-review.txt`. The parent independently checked its
history result. Across all reachable file history there are nine distinct
`process.cpp` blobs and two formatter versions. Both versions omit wildcard
characters from the quote check. The original omission is in
`51a87e44e7a02fab4c4494fa2bbf3903f1a7be73`; the later formatter change in
`2ee1c68df2edd4cf3e91a856224ed94276af30c6` changes backslash handling only.
The parent's later snapshot contains 125 refs and is saved in
`evidence/full-history-audit.json`. T3 checkpoint refs changed during the work,
so this count differs from the reviewer's earlier count of 104 refs.

## Source trace

`src/process.h:58-60` requires command text that a shell reads back as the
same arguments. At `src/process.cpp:240`, the quote-trigger set omits `*`,
`?`, and `[`. Each literal pattern reaches `s += a` at line 241 and is
printed without quotes. A POSIX shell can then expand it into file names.

`src/build.h:87` uses this formatter for verbose and dry-run command text.
`RunProcess` at `src/process.cpp:33-46` passes separate arguments to the
process library. The confirmed defect affects reuse of printed text.
Severity remains low, as stated in the hunt report.

## Focused check

Run from this repo:

```sh
python3 test/verify_f11_process_quote/check.py --ref 4d64db59728578ef6c58f85aa40f1b4d7bcc88e6
```

The checker exports the production source from that exact commit. It builds
`process.cpp` and `progress.cpp` with a small driver that calls
`goose::CommandLineText`. It does not copy the formatter logic. The source
hashes, driver hash, binary hash, and full build command are in
`evidence/current-master.stdout.txt`. The native build succeeds with Debian
C++ 14.2.0 on Linux. No prebuilt Goose executable is used.

The driver formats `set --` plus each test argument. `/bin/sh` (dash) reads
that text in a temporary directory that contains only `a.c` and `b.c`.
The shell then prints its positional arguments with NUL separators.
The checker compares these arguments with the original literal input.

| Literal input | Printed text | Shell arguments | Result |
| --- | --- | --- | --- |
| `plain.c` | `set -- plain.c` | `plain.c` | PASS |
| `two words.c` | `set -- "two words.c"` | `two words.c` | PASS |
| empty string | `set -- ""` | one empty argument | PASS |
| `*.c` | `set -- *.c` | `a.c`, `b.c` | FAIL |
| `?.c` | `set -- ?.c` | `a.c`, `b.c` | FAIL |
| `[ab].c` | `set -- [ab].c` | `a.c`, `b.c` | FAIL |

The checker exits **1**, as intended while the defect is present. All three
controls pass. All three literal wildcard cases fail. Raw stdout, empty
stderr, and exit status are saved under `evidence/current-master.*.txt`.

## Scope and checkpoints

This is verification only. No product code was changed. No full Goose
compiler build, full test suite, benchmark, or timing test was run. The
focused native build tests the actual formatter from current `origin/master`.
Windows and macOS shell behavior was not tested. No performance or memory
claim is made.

- `d2b87ff2`: focused checker, driver, and branch audit.
- `78e7a76b`: current-master build and shell results.
- The final head commit is reported in the handoff. A report cannot contain
  the hash of its own commit.
