# Goose bug review 2026 10 25

This review checks ordinary functional behavior at baseline `ad75c5af7afdd589a9ba215e9e04ac9b01f24505` on branch `hunt/astra-goose-r1`. Product code must remain unchanged. Only the report and focused tests may be committed. No benchmarks, timing tests, or full test suites will run.

## Review scope

- Front end: lexer, parser, name resolution, and type checks. GPT-6.1-Sol, high reasoning.
- Back end: optimization and code generation. GPT-6.1-Sol, high reasoning.
- Standard library and runtime: ordinary data operations. GPT-6.1-Sol, high reasoning.
- Language server: source positions, workspace state, and editor features. GPT-6.1-Sol, high reasoning.
- Build tools: command handling, packages, native dependencies, and process results. Claude Code Opus, high effort, read-only.
- Parent reviewer: independent checks, small test runs, report, and commits.

Each confirmed finding will state the file, line, trigger, expected result, actual result, and evidence. Source traces may serve as evidence when execution would need a large build or an unavailable platform. Unverified risks will not enter the confirmed list.

## Validation limits

The existing compiler `/home/dev/Projects/goose/build/goose` is used for tiny checks. Its SHA-256 is `0998d058cb984372fe6b7d077a64bef679d0743071daa40a4fc41d9c20c920ec`. Its original build commit is not recorded, so executable results support, but do not replace, the source trace at the reviewed baseline. No compiler rebuild is run. Tool connection failures interrupted some source reviews; final coverage will list their limits.

## Finding 1 Incorrect reassociation of a function that discards a value

Severity: high. Location: `src/optimize_reassoc.h:122` (also lines 97–100 and 116).

The min/max shape check accepts a plain parameter expression in the `if` body. It does not require a return statement. In `if x < y { x; } return y;`, `x;` is discarded and the function always returns `y`. The optimizer treats this function as a commutative min/max operation and changes operand order inside a loop. This changes program output.

Evidence:

- `src/typecheck_flow.h:2184` states that ordinary expression statements compute and discard their values.
- `Returned` at `src/optimize_reassoc.h:97` accepts either `Return(Ident)` or a bare `Ident`.
- `MinMaxShaped` at line 122 uses that helper on the then-arm statement without checking that the statement is a return.
- `Try` flattens nested calls, separates loop-carried operands, and puts those operands last at lines 188–193. For `select_right(select_right(x, 2), 3)`, with `x = 1` and assigned in the loop, it produces the equivalent of `select_right(select_right(2, 3), x)`.
- Original result: `3`. Reordered result: `1`.

The complete 11-line program is `test/bug_hunt_20261025/fixtures/reassoc_discarded_value.goose`. Run:

```sh
python3 test/bug_hunt_20261025/check_reassoc.py --goose /home/dev/Projects/goose/build/goose
```

Observed output:

```text
-O0: expected 3; actual 3; exit 0; PASS
-O2: expected 3; actual 1; exit 0; FAIL
```

The checker exits 1 by design while the bug is present. Optimizer diagnostics report one reassociation for `-O2`. No product fix was made. A later fix should require a real return statement in the then arm and retain support for a valid function tail expression.

## Finding 2 Qualified completion inserts the wrong name

Severity: medium. Location: `src/lsp_features.h:1767` (also lines 1768–1776).

When the cursor is outside a declaration's namespace, `ScopeCompletions` passes `qualify=true` at line 1843. `NamespaceCompletions` builds a label such as `helper::twice`, but passes the bare `leaf` (`twice`) as the insertion text. `Completions::Write` sends that override at line 1742. Selecting the item can insert an unresolved name, or a different declaration with the same bare name.

The focused check uses the existing `test/lsp/complete.goose` fixture. It checks both ordinary scope completion and completion after an explicit namespace prefix:

```sh
python3 test/bug_hunt_20261025/check_completion.py --goose /home/dev/Projects/goose/build/goose
```

Observed output:

```text
label='helper::twice'; expected insertion='helper::twice'; actual='twice'; FAIL
label='twice'; expected insertion='twice'; actual='twice'; PASS
```

The check exits 1 while the defect is present. A later fix should use the qualified insertion text when `qualify` is true.

## Finding 3 Call hierarchy can return a stale call graph

Severity: medium. Location: `src/lsp.h:117`.

A `callHierarchy/incomingCalls` or `callHierarchy/outgoingCalls` request after a document change can read the previous analysis. Unlike the supported refreshable features, call hierarchy has no refresh request after the new analysis finishes.

Evidence is a source trace; no test that depends on scheduling was run:

1. Start with an analyzed function `caller` whose body calls `a`. Keep its name and source position fixed.
2. `textDocument/didChange` changes the body to call `b`. The handler at `src/lsp.h:160` calls `Workspace::Change`. At `src/lsp_workspace.h:208` it stores the new text, and at line 209 it marks the root dirty through `Touch`. The existing analysis is retained.
3. Process a queued `callHierarchy/outgoingCalls` before `AnalyzeDue`. `Server::Run` at `src/lsp.h:228` handles queued messages and continues; analysis is a separate branch at line 233.
4. `AsksAboutDocuments` at line 117 returns false because this method neither starts with `textDocument/` nor equals `workspace/symbol`. Thus line 137 does not call `Settle`.
5. The handler at line 204 calls `OutgoingCalls`. `FnOfItem` at `src/lsp_features.h:1424` calls `Workspace::Locate`, which returns the stored analysis directly at `src/lsp_workspace.h:347`. The loop at `src/lsp_features.h:1504` reads that old analysis's occurrences.
6. The response still lists `a`; the current document calls `b`. Incoming calls follows the same stale-analysis path at lines 1474–1488.

A later fix should include both call-hierarchy methods in the document-settlement predicate. The source condition and handler path establish this defect without a timing measurement.

## Finding 4 Tail call rewrite loses an earlier argument value

Severity: high. Location: `src/optimize_tre.h:192`.

A recursive call must evaluate and keep its arguments from left to right (`docs/goose_spec.md:198`). `Rebinds` skips an argument when it is the same parameter. If a later argument changes that parameter, the loop rewrite uses the changed value instead of the saved earlier argument.

Evidence: `keep_first` in `test/bug_hunt_20261025/fixtures/optimizer_values.goose:1` returns `keep_first(x, { x += 1; n - 1 })`. It starts with `(7, 3)`. The source call keeps 7 for the first argument before it changes the current frame's `x`. Every recursive callee thus receives 7. At line 192 the rewrite drops that first argument. `Step` at lines 313–319 only assigns `n` from the second argument; that expression increments the loop's `x`. Three iterations leave `x = 10`.

Observed: `-O0` returns `7` (correct); `-O2` returns `10` (wrong). A later fix must preserve every earlier argument value that a later argument can change.

## Finding 5 Tail call accumulator includes an abandoned operation

Severity: high. Location: `src/optimize_tre.h:286` (also lines 363–373).

For `10 + self(argument)`, the rewrite adds 10 to its accumulator before it evaluates the argument. If that argument returns from the current function, the source abandons its pending addition. The rewritten function instead adds the accumulator to the early-return value, including the term that should have been abandoned.

Evidence: `leave_arg` in `test/bug_hunt_20261025/fixtures/optimizer_values.goose:6` calls itself from `n = 2`. At `n = 1`, its argument executes `return 100` before a recursive call occurs. Only the outer frame adds 10, so the result must be 110. `Step` at lines 286–289 adds 10 in each iteration before argument evaluation. `FoldReturns` at lines 363–373 wraps the early return with the accumulator (20), producing 120.

Observed: `-O0` returns `110` (correct); `-O2` returns `120` (wrong). A later fix must defer committing the current term until argument evaluation finishes, or reject this rewrite when an argument can return.

## Finding 6 Constant casts skip the source f32 rounding

Severity: medium. Location: `src/optimize.h:1318` (also line 1329).

A binding with an explicit `f32` type must hold an `f32` value. `16777217.0` rounds to `16777216.0` at that precision. Constant propagation keeps the literal's double-precision payload, and the cast folder reads it without first rounding to the source type.

Evidence: the fixture declares `let x: f32 = 16777217.0`, then prints `x as! i64` and `(x as f64) == 16777216.0`. Expected output is `16777216` and `true`; both optimization levels print `16777217` and `false`.

Source trace: `FltLit::Check` at `src/typecheck_nodes.h:21` carries the literal payload unchanged. `OptStmt` stores the literal at `src/optimize.h:482`, and `CloneLit` copies its double value at line 223. The integer cast reads `fl->val` at line 1318. The widening float cast at line 1329 also keeps it unchanged when the destination is `f64`. In contrast, `FltLit::CgX` at `src/codegen_nodes.h:29` selects an `f32` literal when the value reaches code generation with its source type. The specified IEEE `f32` semantics are in `docs/goose_spec.md:229`; typed bindings are covered by section 6.3.

A later fix must preserve the committed source precision during propagation and folding.

## Combined optimizer evidence

Findings 4–6 share one 20-line fixture. Run:

```sh
python3 test/bug_hunt_20261025/check_optimizer_values.py --goose /home/dev/Projects/goose/build/goose
```

Observed output:

```text
-O0 argument snapshot: expected 7; actual 7; PASS
-O0 early return: expected 110; actual 110; PASS
-O0 f32 to integer: expected 16777216; actual 16777217; FAIL
-O0 f32 to f64: expected true; actual false; FAIL
-O2 argument snapshot: expected 7; actual 10; FAIL
-O2 early return: expected 110; actual 120; FAIL
-O2 f32 to integer: expected 16777216; actual 16777217; FAIL
-O2 f32 to f64: expected true; actual false; FAIL
```

The checker exits 1 while the defects are present. The `-O2` diagnostics report two tail loops. No product fixes were made.

## Review progress

- The baseline worktree was clean.
- The initial scope was committed as `07493655`.
- Four GPT review areas and one read-only Claude review were assigned. Tool failures required retries and paused some reviews.
- The standard-library native reviewer read the small modules and `runtime_ext.h`, found no confirmed defect, and could not finish after tool failures.
- No product changes, benchmarks, timing tests, or full test suites.

## Confirmed findings

1. High — `src/optimize_reassoc.h:122`: a discarded parameter value is treated as a return. The source trace and focused test above show output changing from `3` at `-O0` to `1` at `-O2`.

2. Medium — `src/lsp_features.h:1767`: a qualified completion inserts its bare name. The focused protocol check returns `twice` for label `helper::twice`.
3. Medium — `src/lsp.h:117`: call-hierarchy requests skip document settlement. The source trace returns an old callee after a pending edit.

4. High — `src/optimize_tre.h:192`: an earlier argument value is not saved. The focused test returns `10` at `-O2`, where `7` is required.
5. High — `src/optimize_tre.h:286`: the accumulator includes an operation abandoned by an early return. The focused test returns `120` at `-O2`, where `110` is required.
6. Medium — `src/optimize.h:1318`: a constant cast skips source `f32` rounding. Both levels return `16777217` and `false`, where `16777216` and `true` are required.

Branch: `hunt/astra-goose-r1`.
Reviewed source HEAD: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
The final report will identify the final evidence checkpoint. A commit cannot contain its own SHA; the containing report commit can be obtained with `git log -1 --format=%H -- BUG_HUNT_REPORT.md`.
