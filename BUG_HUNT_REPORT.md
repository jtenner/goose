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

## Review progress

- The baseline worktree was clean.
- The initial scope was committed as `07493655`.
- Four GPT review areas and one read-only Claude review were assigned. Tool failures required retries and paused some reviews.
- The standard-library native reviewer read the small modules and `runtime_ext.h`, found no confirmed defect, and could not finish after tool failures.
- No product changes, benchmarks, timing tests, or full test suites.

## Confirmed findings

1. High — `src/optimize_reassoc.h:122`: a discarded parameter value is treated as a return. The source trace and focused test above show output changing from `3` at `-O0` to `1` at `-O2`.

Branch: `hunt/astra-goose-r1`.
Reviewed source HEAD: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
The final report will identify the final evidence checkpoint. A commit cannot contain its own SHA; the containing report commit can be obtained with `git log -1 --format=%H -- BUG_HUNT_REPORT.md`.
