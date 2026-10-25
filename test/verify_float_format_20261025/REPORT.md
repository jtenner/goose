# Fixed decimal formatting verification

Verdict: **CONFIRMED**. No product files were changed.

The reviewed baseline and current local `master` are both
`ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
The hunt report and checker were read from
`hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.
Scope: finding 9, `stdlib/std.goose:1067`, only.

## Branch check before execution

`evidence/branch_audit.json` records all 42 local and remote-tracking refs
present in this repository at the check. No remote fetch was done.
A ref is unlanded for this check if its head is not an ancestor of local
master. Every such ref has the same `stdlib/std.goose` content as master:
SHA-256 `2243c2ef52ba5045b275eea35252d09f36544987c6884f4a8d35579fa6f781ff`.

The product changes and history on these branches were checked. They add
benchmark support or root structs, or contain only test and document changes.
The scalar rounding expression is unchanged. The root-struct changes to
`src/optimize.h` and `src/typecheck_nodes.h` concern root metadata and root
construction. The benchmark changes concern entry points and input records.
No covering fix was found. Uncommitted changes in other worktrees were not
part of this branch check.

## Current build and focused run

The hunt used a binary with no recorded build commit. This verification
instead uses `/tmp/goose-f1-reassoc-build/goose`, an existing Debug build from
`/home/dev/.t3/worktrees/goose/verify-goose-f1-reassoc`.
Its compiler, standard-library, CMake, and third-party source files have no
diff from current master. Its source-worktree head at the check was
`864ad2fc26dbf490be8b6c3bf0bec194335c28c5`; its extra commits contain verification
files only. `evidence/build.json` records the source check and build flags.

`make -q goose` returned 1. The dry run showed no compile or link command. `make -j1 goose` then
succeeded with no compile or link step. The binary SHA-256 was unchanged:
`7d26abb67ed71cb797c8cbd77ae9766251a35fc7b23b6de839c11cc977d2c73f`.
The build output is saved in `evidence/build.stdout.txt` and
`evidence/build.stderr.txt`. This reused the existing current-source build
and avoided a compiler rebuild on the shared host.

Run from the repository root:

```sh
python3 test/verify_float_format_20261025/check.py \
  --goose /tmp/goose-f1-reassoc-build/goose \
  --evidence-dir test/verify_float_format_20261025/evidence/current-master
```

The checker uses this branch's `stdlib` explicitly. Its fixture checks the
same operation as the hunt's large-float case, plus small controls. It does
not run the hunt's unrelated UTF-8 or line-input checks.

```text
input integer cast: expected 4503599627370497; actual 4503599627370497; PASS
addition trace: expected 4503599627370498; actual 4503599627370498; PASS
large odd integer: expected 4503599627370497; actual 4503599627370498; FAIL
lower even control: expected 4503599627370496; actual 4503599627370496; PASS
upper even control: expected 4503599627370498; actual 4503599627370498; PASS
negative odd integer: expected -4503599627370497; actual -4503599627370498; FAIL
half-up control: expected 4; actual 4; PASS
two-decimal control: expected 0.01; actual 0.01; PASS
Goose exit: 0
Checker exit: 1
```

The checker exits 1 by design while this defect is present. Raw stdout,
stderr, arguments, exit codes, and hashes are saved in
`evidence/current-master/`. Only one focused Goose invocation was run.
No full suite, benchmark, timing test, or performance measurement was run.

## Source trace

The contract at `docs/stdlib.md:332` and `stdlib/std.goose:1051` requires fixed
decimal formatting rounded half up. An exact integer with zero decimal
places must remain the same integer.

1. `4503599627370497.0` is `2^52 + 1`, exactly representable in binary64.
   The direct integer-cast control also confirms the input value in Goose.
2. With `decimals = 0`, the loop at line 1064 has no iterations. `scale`
   remains exactly 1.0; multiplying by it leaves the value unchanged.
3. Line 1067 adds 0.5. Binary64 spacing in this range is 1. The exact sum
   `4503599627370497.5` is halfway between two representable integers.
   Round-to-nearest, ties-to-even selects `4503599627370498.0`.
   The separate addition trace prints this value as an integer.
4. The `as! i64` cast receives that already changed integer. It is well
   inside the signed 64-bit range. `iscale` is 1, so line 1069 prints
   `4503599627370498`. No fractional formatting branch is taken.

The negative case emits a minus sign at lines 1059-1061, then follows the
same magnitude calculation. This accounts for its wrong result too.
The failure occurs in the rounding expression, before integer conversion
or decimal digit output. Severity: medium, as in the hunt report.

## Review and checkpoints

The focused fixture, checker, and branch evidence were committed in
`13fc8042`. The source trace and execution evidence were committed in
`f736de1d`. The final checkpoint adds the independent review record.

Claude Code Opus completed its read-only review with high effort and exit 0.
It read the numbered source extract, the documented contract, the Goose
fixture, and the Python checker. It independently confirmed the same defect
and controls from the source. It did not run commands or inspect the branch
audit or execution evidence, as instructed. The parent verified its main
finding against the source and focused run above. Its wider observations
and possible fixes were not tested or adopted.

The review used normal authentication, tools `Read,Glob,Grep`, disallowed
`mcp__*`, permission mode `dontAsk`, and no `--bare` option. No authentication
failure or denied required read was reported. The command, review scope,
source extract, stdout, stderr, and exit status are saved in
`evidence/claude/`, with the original files outside the repository at
`/tmp/goose-f9-float-format-review`. This was a complete review of the small
source-and-test scope, not a review of all unlanded compiler changes.

Verdict: **CONFIRMED**.
Branch: `verify/goose-f9-float-format`.
Head: the commit containing this report; see the final handoff for its exact SHA.
