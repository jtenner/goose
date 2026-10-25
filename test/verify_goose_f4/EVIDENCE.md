Goose hunt finding 4 is CONFIRMED.

The defect is at `src/optimize_tre.h:192`. It loses an earlier by-value
argument when a later argument changes the same parameter. No product fix
was made in this branch.

The reviewed baseline and local master are
`ad75c5af7afdd589a9ba215e9e04ac9b01f24505`. The hunt report and original
combined checker are on `hunt/astra-goose-r1` at `f536e0b5`.
The focused fixture here copies only `keep_first` from that checker fixture.
It adds calls for `(7, 0)` and `(7, 3)`.

The unlanded-branch check ran before the build and execution. It covered all
42 local and cached remote branch refs, including 18 refs not merged into
local master. All refs contain the same `src/optimize_tre.h` blob:
`8cbd79b6345a5980fe4d1589ec8a1895c74bc8db`. No unlanded commit changes that
file. The other optimizer diffs add benchmark declaration support or change
unrelated literal, clone, and array-result code. They do not guard this
rewrite or save this argument. No covering branch or commit was found.
`branch_audit.json` records the exact refs and commits. `branch_diffs.txt`
records the relevant differing code. The live origin branch list in
`origin_heads.txt` matched the cached origin refs. Upstream refs were
checked as stored in this repository; no fetch was done.

Remote origin/master is `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6`. Its full
Git tree equals the local master tree:
`ef0d4f5fe3b7b27558837c606dd08f31d4366a95`.
Thus the current build's production sources cover both master refs.

A private current-source build passed. It used CMake, GCC 14.2.0, host
`-O0 -g0`, no bundled packages, one build job, and process nice level 10.
All compiler and backend objects were built from source in
`/tmp/goose-f4-current-build`. No unknown prebuilt compiler or backend
archive was used. Host compiler optimization flags are separate from the
Goose program's `-O0` and `-O2` options. `build_identity.txt`, `configure.log`,
and `build.log` record the inputs, commands, exit codes, and binary hash.
The production input diff from master was empty before and after the build.

Run the focused checker with:

```sh
python3 test/verify_goose_f4/check_tail_argument.py --goose /tmp/goose-f4-current-build/goose
```

The raw results are in `check.stdout`, `check.stderr`, and `check.exit`:

```text
-O0 base case: expected 7; actual 7; PASS
-O0 argument snapshot: expected 7; actual 7; PASS
-O2 base case: expected 7; actual 7; PASS
-O2 argument snapshot: expected 7; actual 10; FAIL
Checker exit: 1
```

Both compiled programs exited 0. The checker exits 1 because the result is
wrong. Compiler diagnostics report zero tail loops at `-O0` and one at
`-O2`; they report zero base-case rewrites and zero reassociations at both
levels. This isolates the requested tail-call defect.

The source trace agrees with execution:

1. `docs/goose_spec.md:198` requires left-to-right evaluation. Line 203
   states that an earlier by-value operand is read before a later operand
   executes. The call first saves 7 for x. The next argument increments the
   caller's x and supplies n - 1. Each new recursive frame must receive 7.
2. `src/optimize_tre.h:192` skips the identity argument x. `Rebinds` keeps
   only the n expression. It does not test whether that expression writes x.
3. `Step` at lines 291-319 therefore has one rebind. It creates no argument
   temporaries and assigns n from the block that increments x. It then
   repeats the loop in the same frame. After three increments, x is 10.
4. `generated_keep_first_O0.txt` shows the emitted C saving `t2 = x_g`
   before the increment and passing t2 to the recursive call.
   `generated_keep_first_O2.txt` shows the emitted loop incrementing x_g,
   assigning only n_g, and returning the changed x_g at the base case.
   These are exact function excerpts; each records the full generated
   file hash. Full generated C is retained under `/tmp/goose-f4-review-packet`.
   The `emit_O0.txt` and `emit_O2.txt` files record successful emit commands.

The first checkpoint, `029213ae`, committed the isolated fixture, checker,
and initial scope. This checkpoint commits the results and source evidence.
Only `test/verify_goose_f4/` files changed. No full test suite, benchmarks,
performance tests, or timing measurements were run.

Independent review limits are recorded, not treated as completed reviews.
The GPT-6.1-Sol high-reasoning branch-audit child failed before it started.
The parent completed the recorded branch audit. Claude Code returned exit
1 with: "You've hit your session limit · resets 9:30am (UTC)". It returned
no source assessment. No authentication changes or workaround were used.
Its brief and raw stdout, stderr, and exit status are included here.
The invocation from this repository root was:

```sh
claude -p "Read /tmp/goose-f4-review-packet/brief.txt and perform the requested independent review. Respond with source-based findings and coverage." \
  --model opus --effort high --tools 'Read,Glob,Grep' --disallowedTools 'mcp__*' \
  --permission-mode dontAsk --output-format text \
  --add-dir /tmp/goose-f4-review-packet /home/dev/.t3/worktrees/goose/verify-goose-f4-tre-arg
```

Verdict: CONFIRMED.
Branch: `verify/goose-f4-tre-arg`.
Head commit: the report checkpoint at `HEAD`; its full SHA is in the final handoff.
