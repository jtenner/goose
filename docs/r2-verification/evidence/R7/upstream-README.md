# Type-flow checks

These tests cover three ordinary correctness defects. They do not change product code.
Run them from the repository root:

```sh
python3 test/bug_hunt_r2/type_flow/check.py --goose build-hunt-r2/goose
```

The checker exits 1 while the defects are present. It expects valid programs to
pass. The negative control must fail for the specified optional-type reason.
Use `--evidence-dir /tmp/goose-r2-type_flow/clean-evidence` to save each command,
exit status, stdout, and stderr as JSON.

The tests were run with the compiler built from this worktree. Its SHA-256 was
`89782b6b17b5e8229b6daf2211ad7a6d9365541a3a3ed3bc22a84a289eca07cc`.
The source commit was `47d155734b750965448ed61ad0e347e0b963324e`.
All checks used `-O0`. No benchmarks, timing tests, or full test suites ran.

## 1. A false while condition does not narrow the exit

Severity: medium. Source: `src/typecheck_flow.h:1848`.

`while_false_exit.goose` is valid. Once `while !n` ends through its condition,
`n` is non-null. The body returns, so it supplies no other loop exit. Expected:
the checker accepts the function and `get(null)` returns 1. Actual: line 3 is
rejected with `expected a value of type i64, got i64?`.

The same failure occurs for `while n == null` in
`while_false_equality.goose`. Replacing `while` with `if` passes and runs with
output `1`. The negative control `while_break_negative_control.goose` correctly
fails: its break can exit while `n` is null.

Source trace: `CheckWhile` saves the state after checking the condition, applies
`NarrowCond(cond, true)` to the body, then restores the saved state on exit.
It omits `NarrowCond(cond, false)` before it joins the break states. The rule in
`docs/goose_spec.md:2010` says that narrowing after a loop is what holds at every
exit, including a while condition found false. `NarrowCond` at line 919 already
supports false-sense negation and equality.

Fix direction: narrow the restored condition state with false sense before
joining break flow. Keep the break negative control to prevent narrowing facts
from crossing an exit that does not establish them.

## 2. A break whose value exits first creates a false loop or block exit

Severity: medium. Source: `src/typecheck_flow.h:2152`; consumers at lines 1744
and 1829.

`break_loop_return.goose` has `loop { break { return 7; 3 }; };`. The return
leaves the function before the break can run. Expected: accept the function,
which returns 7. Actual: `function get can fall off the end without returning
value(s)`. `break_block_return.goose` shows the same error for `block`.

`break_unreachable_suffix.goose` puts `unknown()` after that loop. Expected:
the suffix is neither checked nor emitted, as specified by
`docs/goose_spec.md:2353` in section 7.3. Actual: `unknown function: unknown`.
The direct `loop { return 7; };` control passes and runs with output `7`.

Source trace: checking the break value sets `reachable` false. `NoteBreak`
nevertheless sets `sc.hasbreak = true` before it checks `reachable`. The loop
and block then restore reachability from that flag. The break value's type is
also recorded by `CheckBreak`, although no break value reaches the target.

Fix direction: do not record an exit or join a break value after its evaluation
has already left control flow. Cover both the loop and block consumers and the
unreachable suffix.

## 3. A large unsigned literal prevents an argument branch from adapting

Severity: medium. Source: `src/typecheck_flow.h:1016`, with the integer-constant
helper at `src/typecheck.h:2020`.

`u64_branch_argument.goose` passes `if c { 18446744073709551615 } else { 1 }`
to a sole function with a `u64` parameter. Both branches fit that parameter.
Expected: accept, with output `18446744073709551615` for the selected branch.
Actual: `branches have mismatched types: u64 vs i64`.

The same branches assigned to an explicitly typed `u64` binding pass and run
with the expected output. A direct argument whose two branches are large
unsigned literals also passes and prints `18446744073709551614`.

Source trace: `MergeVals` combines all-constant branches only when `IntConsts`
accepts both. `IntConsts` excludes unsigned values above `i64.max`. Each
`adapt` call then refuses to adapt a constant to another constant, and
`UnifyBranch` rejects the resulting `u64`/`i64` pair. The argument fails during
this unconstrained check, before its `u64` destination can adapt the branches.
The all-literal branch rule in `docs/goose_spec.md:2028` explicitly permits
integer branches to adapt to a destination when every value fits it.

Fix direction: preserve unsigned literal values during the branch join, or
defer this join error until the argument's destination type is known. Do not
treat the high unsigned value as a negative signed constant.

## Coverage and limits

Read the complete expansion checker and the control-flow portions of
`typecheck_flow.h`, including numeric branch joining, match coverage, loop
binding, breaks, and continues. Read the related rules and selected existing
tests. Also read the constant-bound helper, unreachable-statement pruning, and
the return checker as context. No new confirmed defect was found in match
coverage, typed range bounds, or expansion constant handling. Those areas were
not exhaustively tested. Most reference-provenance code in the first half of
`typecheck_flow.h` was outside this ordinary-semantics review.

These findings are separate from all eleven areas in the prior round. No
memory-safety, exploit, performance, or allocation claim is made.
