# Verification of Goose finding 1

CONFIRMED: `src/optimize_reassoc.h:122` accepts a discarded parameter expression as a return. The focused test prints the wrong result at `-O2` on a fresh compiler build.

## Branch check before execution

Current local master and the hunt's reviewed baseline are both `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`. The hunt report and focused test were read from `hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.

Before building or running the test, all 41 local and remote-tracking refs in this repository were checked. No unlanded branch covers this defect. Every ref that contains `src/optimize_reassoc.h` has the same blob as master: `8f18f84b763895ceb74bbfcf585955d1562d3fc8`. The file's all-ref history contains only its introduction, `4aa2afe55aa7dd814168d9d82cd39d3c40142744` (Regroup integer min/max chains around a loop-carried operand). Other refs have no such file. The full ref list, commit IDs, and merge status are in `evidence/branch_audit.json`. This check covers refs present in the repository; no remote fetch was made.

The first checkpoint, `40938e477ac326d309acecf3bb28ae9a395cd286`, saves this audit and exact copies of the hunt checker and its 11-line fixture.

## Focused check on current master source

A fresh compiler was built in `/tmp/goose-f1-reassoc-build`, from this verification checkout at the first checkpoint. Its production files match current master. The compiler build used `-O0 -g0`, one job, reduced CPU priority, and no optional built-in packages. These native build flags do not disable the Goose `-O2` optimizer under test. The CMake commands, compiler version, flags, source identity, and binary SHA-256 are saved in `evidence/build_identity.json`. Build and configuration logs are also saved.

Run from this branch:

```sh
python3 test/verify_goose_f1_reassoc/check_reassoc.py --goose /tmp/goose-f1-reassoc-build/goose
```

Result:

```text
-O0: expected 3; actual 3; exit 0; PASS
-O2: expected 3; actual 1; exit 0; FAIL
```

The checker exits `1`, as designed when the defect is present. Both Goose runs exit `0`. The `-O2` diagnostics report `1 reassociated`. Full checker output and its command and exit status are saved under `evidence/checker*`.

The fresh executable's SHA-256 is `7d26abb67ed71cb797c8cbd77ae9766251a35fc7b23b6de839c11cc977d2c73f`. The hunt's prebuilt executable of unknown source commit was not used for this verification.

## Source trace

`select_right(x, y)` contains `if x < y { x; } return y;`. The statement `x;` discards its value; the function always returns `y`. The required result of `select_right(select_right(1, 2), 3)` is therefore `3`.

- `src/typecheck_flow.h:2184-2200` establishes the discard behavior for an expression statement.
- `src/optimize.h:1251-1253` attempts reassociation before optimizing call arguments.
- `src/optimize_reassoc.h:97-100` makes `Returned` accept either a plain identifier or a return of one.
- `src/optimize_reassoc.h:116-123` uses that helper on the then-arm statement without requiring `Return`. The function thus passes the min/max shape check.
- `Try` marks `x` as loop-carried because the loop assigns it. It separates operands `[x, 2, 3]` into non-carried `[2, 3]` and carried `[x]`.
- `src/optimize_reassoc.h:188-193` rebuilds the calls in that order. The result is equivalent to `select_right(select_right(2, 3), x)`, with the old `x = 1` saved before the calls. This returns `1`.

A function that returns its second argument is not commutative. The shape check permits an invalid min/max rewrite. The source excerpts and derivation are saved in `evidence/source_trace.txt`.

## Review and limits

A read-only Claude Code review was attempted from the repository root, with normal authentication, model `opus`, effort `high`, tools `Read,Glob,Grep`, no MCP tools, and permission mode `dontAsk`. It exited `1` with: `You've hit your session limit`. It returned no source assessment. Its brief, invocation, stdout, stderr, and exit status are saved in `evidence/claude-*`. No credential changes or bypass were attempted. The source trace and fresh-build execution above were checked by the parent verifier.

Verification only. No production code was changed. No full test suite, benchmarks, timing tests, or performance measurements were run. This check covers this finding and this fixture only.

Verdict: **CONFIRMED**.
Branch: `verify/goose-f1-reassoc`.
Head commit: `HEAD` of this branch after the report checkpoint; the final handoff gives its full SHA.
