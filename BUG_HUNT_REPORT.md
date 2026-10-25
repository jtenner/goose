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

## Finding 7 UTF8 iteration accepts invalid continuation bytes

Severity: medium. Location: `stdlib/std.goose:1377`.

`each_utf8` promises replacement code point `0xFFFD` for malformed bytes (`docs/stdlib.md:348`). The two-byte branch checks the lead byte and available length but not the continuation byte. For `[0xC2, 0x41]`, line 1378 masks the ASCII `A`, computes 129, and consumes both bytes. Expected callbacks: `[65533, 65]`; actual: `[129]`. A valid `[0xC2, 0xA2]` control returns `[162]`.

The three- and four-byte branches at lines 1380–1387 use the same unchecked masking. A later fix should validate a sequence before consuming its bytes. The focused test checks the two-byte defect and a valid control only.

## Finding 8 Line input removes a carriage return at EOF

Severity: medium. Location: `src/runtime/runtime_os.h:424`.

The comment at line 413 and `docs/stdlib.md:618` specify removal of a newline and the CR before it. For input `ab\r` followed by EOF, the loop at lines 419–423 ends with `c == EOF`. Line 424 still strips CR because it only checks the last byte. Expected: first call returns true with bytes `[97, 98, 13]`, then false. Actual: true with `[97, 98]`, then false. The control input `ab\r\n` correctly returns `[97, 98]`.

A later fix should remove CR only when a newline was consumed. The runtime source trace confirms this at the baseline; execution used the existing binary described above.

## Finding 9 Fixed decimal formatting changes an exact integer

Severity: medium. Location: `stdlib/std.goose:1067`.

`format_flt` promises fixed decimals rounded half up (line 1051). For the exactly representable `f64` integer `4503599627370497.0` and zero decimal places, no rounding is needed. Line 1067 nevertheless adds `0.5` to `x * scale`. At this magnitude, adjacent `f64` values are one apart. The half-way addition rounds to the even integer `4503599627370498` before the cast. The function prints that wrong integer.

Expected: `4503599627370497`. Actual: `4503599627370498`. The input is within the `i64` conversion range. A later fix should avoid adding a half unit when the scaled value is already integral at its floating-point precision.

## Standard library evidence

The small checks use this branch's standard-library source explicitly:

```sh
python3 test/bug_hunt_20261025/check_stdlib.py --goose /home/dev/Projects/goose/build/goose
```

Observed output:

```text
large float: expected ['4503599627370497']; actual ['4503599627370498']; FAIL
UTF-8: expected ['65533', '65', '162']; actual ['129', '162']; FAIL
CR at EOF: expected ['true', '97', '98', '13', 'false']; actual ['true', '97', '98', 'false']; FAIL
CRLF control: expected ['true', '97', '98', 'false']; actual ['true', '97', '98', 'false']; PASS
```

The checker exits 1 while the defects are present. The runtime comes from the existing executable. No native rebuild was run.

## Finding 10 Process wrapper can deadlock a child that reads stdin

Severity: medium. Location: `src/process.cpp:61`.

This is a latent failure for a tool or wrapper script that consumes stdin before producing output. `RunProcess` supplies no input and does not close its input pipe before it waits for output.

Source trace: `subprocess_create_ex` retains the parent's stdin writer at `third_party/subprocess/subprocess.h:1758`. The wrapper reads stdout at `src/process.cpp:61`, using blocking `read` at `third_party/subprocess/subprocess.h:2078`. A child waiting for input or EOF keeps stdout open. The writer is closed only inside `subprocess_join`, at `third_party/subprocess/subprocess.h:1939`, but the wrapper reaches join only after the output loop at `src/process.cpp:68`. Thus the parent waits for child output/exit while the child waits for a close the parent cannot reach. Expected: unused input is completed before the output wait. Actual: this sequence cannot complete. No hang or timing test was run. A later fix should define the stdin policy and close unused input before reading output.

## Finding 11 Printed command text changes literal wildcard arguments

Severity: low. Location: `src/process.cpp:240`.

The contract at `src/process.h:58` requires text that a shell reads back as the same arguments. The quote-trigger set omits `*`, `?`, and bracket patterns. Lines 241–242 emit `*.c` without quotes. Thus arguments `tool` and literal `*.c` become `tool *.c`. In a POSIX shell with files `a.c` and `b.c`, that text supplies two file arguments instead of one literal argument. This source trace proves the wrong result. It affects reuse of verbose/dry-run text; direct execution passes argv separately. No shell reproduction was run. A later fix should quote literal pattern characters correctly.

## Claude review record

The initial broad review exited `134` without an assessment. The smaller retry completed with exit `0`. It inspected all of `src/process.cpp` and `src/process.h`, `subprocess.h` lines 100–349 and 831–2200, and relevant callers in `toolchain.h` and `build.h`. The parent and another GPT reviewer independently confirmed findings 10 and 11. The broader build/package scope remains incomplete.

Both runs used normal authentication from the repository root, model `opus`, effort `high`, tools `Read,Glob,Grep`, disallowed `mcp__*`, and permission mode `dontAsk`. Initial brief/stdout/stderr/exit status are saved under `/tmp/goose-hunt-astra-review/claude-*`; retry evidence is under `/tmp/goose-hunt-astra-review/claude-retry/`.

Claude's signal-status observation was not counted as a defect: the wrapper returns nonzero failure and its API does not specify signal-termination encoding. Its read-error, empty-argument, PATH-search, and Windows-status concerns remain unverified. Subprocess helper lines 1–99 and 350–830 and most caller implementations were not fully read.

## Coverage and limits

This is a bounded review, not a complete audit of every source file. Work was split across GPT-6.1-Sol reviewers with high reasoning. The first T3 delegation response was lost, so native fallback reviews overlapped part of the original work. The original task results were later recovered. No reviewer changed product code.

- Front end: the completed partial review read `src/lexer.h` lines 1–60 and 80–549, and `src/parser.h` lines 1390–1510. The remaining lexer/parser sections, most type checks, name resolution, and their tests were not reviewed. The initial front-end task read no source. No confirmed front-end defect was found in the small inspected area.
- Back end: reviewers read the complete tail-recursion transform and the min/max reassociation transform; they read relevant constant propagation, cast folding, base-case, and loop optimization paths. They also read selected scalar code-generation paths, bounds-analysis paths, and the related optimizer, conversion, and argument-evaluation tests. Most aggregate code generation, frame/stack machinery, inlining remapping, and bounds-analysis joins were not audited.
- Standard library and runtime: the small modules `base64`, `binary`, `csv`, `dictionary`, `math`, `vec`, `exception`, `ffi`, and `os`, plus `runtime_ext.h`, were read. Review also covered portions of `std`, `json`, `regex`, and `runtime_os.h`, with focused checks of the confirmed defects. Regex DFA construction, JSON rounding helpers/tables, and several module tests remain unread.
- Language server: the reviewer read `json.h`, `lsp_rpc.h`, and `lsp_workspace.h`, plus the server request loop and relevant completion, call-hierarchy, reference, and rename paths. Selected analysis-index and VS Code client files/tests were read. This was not a full audit of feature rendering, extension-host tests, grammar, or packaged assets.
- Build and packages: the initial read-only Claude Code Opus review exited `134` with empty stdout/stderr and no assessment. Its broad scope is therefore unverified. The smaller retry completed as recorded above. No authentication workaround or credential change was used.
- One language-server lead was not promoted: creating a previously missing import may fail to refresh its importer. The parser's tracking of absent imports was not verified, so this is not a confirmed finding.

The existing binary's original build commit is unknown. Every confirmed finding has a trace through source at the requested baseline; executable output is supporting evidence. Tests that import the standard library explicitly use this branch's `stdlib` directory. Native Windows/macOS behavior was not executed. No performance or memory-footprint claim is made.

## Checkpoints and validation

The scope was committed as `07493655`, the reassociation evidence as `31f9c66e`, the LSP evidence as `fc3ef4c4`, and the tail-call/float-cast evidence as `5da6582c`. Library tests were committed as `e8d4af8f`. An interrupted report write left that checkpoint's report empty; the earlier committed text was restored in `5ca21c9c`, with a follow-up in `1933a740`. The current report was read back and all nine findings were verified present. Subsequent report writes use atomic replacement.

The four standalone Python checks are deliberately failing regression tests for this unfixed baseline. They live outside the normal fixture discovery depth. Their documented controls pass. All four scripts passed a Python syntax check. The final diff contains only this report and `test/bug_hunt_20261025/` files. No product code was changed. No benchmarks, timing tests, full suites, or compiler rebuilds were run.

## Confirmed findings

1. High — `src/optimize_reassoc.h:122`: a discarded parameter value is treated as a return. The source trace and focused test above show output changing from `3` at `-O0` to `1` at `-O2`.

2. Medium — `src/lsp_features.h:1767`: a qualified completion inserts its bare name. The focused protocol check returns `twice` for label `helper::twice`.
3. Medium — `src/lsp.h:117`: call-hierarchy requests skip document settlement. The source trace returns an old callee after a pending edit.

4. High — `src/optimize_tre.h:192`: an earlier argument value is not saved. The focused test returns `10` at `-O2`, where `7` is required.
5. High — `src/optimize_tre.h:286`: the accumulator includes an operation abandoned by an early return. The focused test returns `120` at `-O2`, where `110` is required.
6. Medium — `src/optimize.h:1318`: a constant cast skips source `f32` rounding. Both levels return `16777217` and `false`, where `16777216` and `true` are required.

7. Medium — `stdlib/std.goose:1377`: invalid UTF-8 consumes ASCII. The test returns `[129]` instead of `[65533, 65]`.
8. Medium — `src/runtime/runtime_os.h:424`: line input strips CR at EOF. The test returns `[97, 98]` instead of `[97, 98, 13]`; the CRLF control passes.
9. Medium — `stdlib/std.goose:1067`: fixed-decimal formatting changes an exact integer. The test prints `4503599627370498` instead of `4503599627370497`.

10. Medium — `src/process.cpp:61`: output is awaited before unused stdin closes. The pipe ownership and join trace proves a wait cycle for a child that consumes stdin first.
11. Low — `src/process.cpp:240`: printed commands leave literal wildcards unquoted. The trace changes the one argument `*.c` into shell-expanded file arguments.

Branch: `hunt/astra-goose-r1`.
Reviewed source commit: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
Head at the final review checkpoint: `1b13a480`.
Final report-only commit: `HEAD` on this branch; obtain its exact SHA with `git log -1 --format=%H -- BUG_HUNT_REPORT.md`. The handoff gives that SHA. A commit cannot contain its own SHA, so the literal checkpoint above precedes this report-only finalization.
