# Upstream filing audit

| Finding | Verdict | Upstream location | Fork fix on upstream | Filing route |
| --- | --- | --- | --- | --- |
| F1 | FILE UPSTREAM | `src/optimize_reassoc.h:122` | Applies cleanly | Issue draft F1 |
| F2 | FILE UPSTREAM | `src/lsp_features.h:1763` | Applies cleanly | Issue draft F2 |
| F3 | FILE UPSTREAM | `src/lsp.h:118` | Needs context update | Issue draft F3 |
| F4 | FILE UPSTREAM | `src/optimize_tre.h:192` | Applies cleanly | Issue draft F4 |
| F5 | FILE UPSTREAM | `src/optimize_tre.h:286` | Needs context update | Issue draft F5 |
| F6 | FILE UPSTREAM | `src/optimize.h:223,1307–1320` | Needs context update | Issue draft F6 |
| F7 | FILE UPSTREAM | `stdlib/std.goose:1377` | Applies cleanly | Issue draft F7 |
| F8 | FILE UPSTREAM | `src/runtime/runtime_os.h:424` | Applies cleanly | Issue draft F8 |
| F9 | FILE UPSTREAM | `stdlib/std.goose:1067` | Applies cleanly | Issue draft F9 |
| F10 | FILE UPSTREAM | `src/process.cpp:61` | Applies cleanly | Issue draft F10 |
| F11 | FILE UPSTREAM | `src/process.cpp:240` | Applies cleanly | Issue draft F11 |

The FILE UPSTREAM set is **F1 through F11**. Each bug has a matching upstream
source path and a fresh reproduction. No finding is FORK ONLY or UNCERTAIN. All filing drafts are
issues, as Joshua requested. Nothing has been filed or pushed.

## Scope and build evidence

- Audit date: 2026-10-26 UTC.
- Upstream: `https://github.com/aardappel/goose`, remote `upstream`, branch `master`.
- Fetched and tested upstream tip: `a108677d300cb0e8bbb842c35a353abe67a20c6c`.
- Fork: `https://github.com/jtenner/goose`, remote `origin`.
- Audit branch: `audit/goose-upstream-filings`, starting at `54cb8342bcaaacb4382e78cfeea47a8faa526b1b`.
- Findings: `hunt/astra-goose-r1:BUG_HUNT_REPORT.md`, source baseline `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.

The upstream checkout is detached at the tested commit. It was clean before
and after the tests. Product code was not changed in either repository.
Existing fork fixes were read as isolated changes, including fixes already
landed on fork master. Several named branches contain earlier fixes; their
whole branch diffs are not suitable patch units.

A fresh Release build passed with Linux x86_64, GCC 14.2.0, CMake 4.4.4 and
Ninja. The configure and build commands were:

```sh
cmake -S /tmp/goose-upstream-audit-20261026/upstream   -B /tmp/goose-upstream-audit-20261026/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/goose-upstream-audit-20261026/build -j 2
```

Both exited 0. GCC emitted one `-Wmaybe-uninitialized` warning in
`small_vector.h:48`, inlined into `BCE::ValidateGlobalInvariants`. The warning
did not prevent the build. Compiler SHA-256:
`b9d2a18ab796b7da0db8aeda5ced5709e8071537b62d8e88d363428d3b6db644`.
All Goose program runs used this binary and the pinned upstream `stdlib` explicitly.
The F3 C++ harness separately compiled unchanged upstream source at `-O0` for
its deterministic handler test. The compiler reports `v2026.3-120-ga108677d`.
The LSP `serverInfo.version` is instead the runtime-source hash
`fba599d313fe`: `src/lsp.h:108` calls `RuntimeVersion`, which hashes runtime
source at `src/main.cpp:556–566`. It is not the compiler commit ID.
No result depends on the old hunt binary of unknown build provenance.

Raw commands, stdout, stderr, exit status, fixtures, source hashes and patch
checks are under `/tmp/goose-upstream-audit-20261026/`. Subdirectories are
`optimizer`, `lsp`, `stdlib`, and `process`. The issue appendix below retains
portable reproductions as well. A failing assertion in these tests establishes
the reported bug; it is not a compiler-build failure.

The T3 Codex provider probe and delegation failed before child work started.
Three native GPT-6.1-Sol workers with high reasoning checked optimizer, LSP,
and process findings; the parent checked the library and combined evidence.
No Claude process was used. No full test suite, benchmark, or build of a proposed fix
was run. Patch application checks establish text compatibility, not correctness
of a proposed fix. This audit changes no runtime behavior and makes no speed
or memory claim. Native Windows, macOS, and Android runs are outside its scope.

## F1: Reassociation of a discarded value

**FILE UPSTREAM.** The entire fork-baseline `src/optimize_reassoc.h` matches
upstream. `Returned` at lines 97–100 accepts a bare identifier as well as a
return. `MinMaxShaped` at line 122 uses that helper on a then-arm statement,
although ordinary statements discard their value (`src/typecheck_flow.h:2149–2151`).
The reorder at lines 188–193 then treats a function that returns its second
argument as commutative.

The appendix's 11-line reproduction returned `3` at `-O0` and `1` at `-O2`;
both runs exited 0. Expected: `3` at both levels. The optimized run reports
one reassociation. Evidence: `optimizer/F1-O0.*`, `F1-O2.*`.

The isolated product fix `54ffd16a` and its focused test delta apply cleanly
with `git apply --check`. No re-expression is needed. File an issue using draft
F1 and offer that fix.

## F2: Qualified completion inserts a bare name

**FILE UPSTREAM.** The fork finding points to `src/lsp_features.h:1767`.
Upstream's equivalent function-item code is line 1763, within
`NamespaceCompletions` at lines 1760–1772. Scope qualification occurs at line
1839; the insertion override is emitted at line 1738. The label is qualified,
but the inserted text uses the bare leaf.

A fresh LSP protocol check on upstream's `test/lsp/complete.goose` returned
label `helper::twice` with insertion `twice`, where `helper::twice` is required.
The explicit-prefix control returned label and insertion `twice`, as expected.
The checker exited 1 for the failed assertion; the server exited 0. A second
run with the appendix's two-file example produced the same result and control.
Evidence: `lsp/f2-run.*`, `f2-messages.jsonl`, `f2-server.stderr`.

The isolated product fix `a79f8364` applies cleanly. File issue draft F2 and
offer the fix. This is shared LSP code, not a native-definition addition.

## F3: Call hierarchy reads stale analysis

**FILE UPSTREAM.** The fork finding points to `src/lsp.h:117`. Upstream keeps
its exclusion at `src/lsp.h:118`: only `textDocument/` and `workspace/symbol`
methods pass the initial gate. Settlement is at line 140; call-hierarchy
handlers are at lines 204–207. `Workspace::Change` keeps the old analysis while
marking it dirty (`src/lsp_workspace.h:203–208`). Graph readers in
`src/lsp_features.h:1470–1508` then read that old analysis.

A deterministic C++ harness compiled unchanged upstream `main.cpp` and used
support objects from the clean build. It called the real `Server::Handle`
with an edit followed by a call-hierarchy request, without background work
between them. All three cases failed: outgoing calls of `caller`, incoming
calls of old callee `a`, and incoming calls of new callee `b`. The responses
still showed `caller -> a` after the source changed to `caller -> b`.
Initial-graph and explicit-document-settlement controls passed in all cases.
The build exited 0; the test exited 1 for those three stale-graph assertions.
No sleep or scheduling estimate was used. Evidence: `lsp/f3-build.*`,
`f3-run.*`, `lsp_server_upstream.cpp`, and `binaries.sha256.json`.

The original product fix `fa3cda44` does not pass `git apply --check` unchanged.
Upstream added a formatting exception after the gate; keep that exception
when adding the two call-hierarchy methods. This needs a context update, not
a fork-only feature. File issue draft F3 and offer an upstream-context fix.

## F4: Tail recursion loses an earlier argument value

**FILE UPSTREAM.** The entire fork-baseline `src/optimize_tre.h` matches
upstream. `Rebinds` at line 192 omits an argument that names the same parameter.
A later argument can change that parameter. `Step` at lines 291–319 then fails
to restore the first argument's saved value. This violates left-to-right
argument evaluation (`docs/goose_spec.md:191–198`).

The reproduction returned `7` at `-O0`, but `10` at `-O2`; both exited 0.
Expected: `7` at both levels. The optimized run reports one tail loop.
Evidence: `optimizer/F4-O0.*`, `F4-O2.*`.

The isolated product fix `08431b93` and its focused test delta apply cleanly.
File issue draft F4 and offer that fix; omit the branch's earlier fixes.

## F5: Tail accumulator includes an abandoned operation

**FILE UPSTREAM.** In the same shared `src/optimize_tre.h`, lines 286–289
change the accumulator before recursive arguments finish. A return in an
argument abandons the current frame's pending addition. `FoldReturns` at
lines 363–373 nevertheless includes the already changed accumulator.

The reproduction returned `110` at `-O0`, but `120` at `-O2`; both exited 0.
Expected: `110` at both levels. Only the outer frame should add 10 to the
early return's 100. Evidence: `optimizer/F5-O0.*`, `F5-O2.*`.

The final F5 fix includes work from `c432ebce`, `85ce72bc`, and `c9243c9b`.
The isolated final delta relative to the F4 tip adds the `Abandons` check.
Its original context includes F4's prior guard and does not apply unchanged
to upstream. A context-adjusted patch passes `git apply --check`; the test-only
delta also passes. The intermediate early-block exclusion was removed by the
final fix and should not be offered on its own. File issue draft F5 and offer
the final fix, expressed against upstream.

## F6: Constant casts skip source f32 rounding

**FILE UPSTREAM.** The fork finding points to `src/optimize.h:1318,1329`.
Upstream has the same logic at `src/optimize.h:1307–1320`; `CloneLit` at line
223 copies the double payload without source-width rounding, and line 481
stores that literal. `src/typecheck_nodes.h:21–27` retains the literal payload.
The upstream f32 rules are in `docs/goose_spec.md:222–229` and the distinction
between adaptable literals and committed variable types at lines 2075–2088.

Both `-O0` and `-O2` printed `16777217` and `false`. Expected: `16777216` and
`true` after the explicit f32 binding. Both runs exited 0 and reported folds
and propagations. Evidence: `optimizer/F6-O0.*`, `F6-O2.*`.

Product fix `34db3863` needs a context update in `CloneLit`: the fork has an
adjacent string-literal branch that upstream lacks. The floating-point logic
is shared. A patch with upstream context passes `git apply --check`, as does
the test-only delta. File issue draft F6 and offer an upstream-context fix.

## F7: Invalid UTF-8 continuation bytes

**FILE UPSTREAM.** The fork baseline and upstream have the same `each_utf8`
body at `stdlib/std.goose:1369–1391`. Line 1377 checks the lead byte and length,
but masks an unchecked continuation byte. The three- and four-byte branches
repeat this pattern. `docs/stdlib.md:368` promises U+FFFD for malformed bytes.

At `-O0`, `[0xC2, 0x41]` produced `[129]`, not `[65533, 65]`. The valid
`[0xC2, 0xA2]` control produced `[162]`. The program exited 0; the result
assertion failed. Evidence: `stdlib/F7.*` and `stdlib/results.json`.

The isolated product fix `4f9327d5` applies cleanly. File issue draft F7 and
offer that fix. This audit covers invalid continuation bytes; it does not
claim that the fix establishes every UTF-8 validity rule.

## F8: Carriage return removed at EOF

**FILE UPSTREAM.** The fork and upstream have the same line reader at
`src/runtime/runtime_os.h:415–428`. Line 424 removes a trailing CR without
requiring a consumed newline. `docs/stdlib.md:675–677` says CR is removed before
a newline. The fork-only native-memory functions elsewhere in this header
are separate from this bug.

Input bytes `61 62 0d` followed by EOF produced `true,97,98,false`, not
`true,97,98,13,false`. The `61 62 0d 0a` CRLF control correctly produced
`true,97,98,false`. Both runs exited 0. Evidence: `stdlib/F8-eof.*`,
`F8-crlf.*`, and `results.json`.

The isolated product fix `cee48008` applies cleanly. File issue draft F8 and
offer that fix.

## F9: Fixed decimal formatting changes an exact integer

**FILE UPSTREAM.** The fork baseline and upstream have the same `format_flt`
body at `stdlib/std.goose:1053–1074`. Line 1067 adds `0.5` before the integer
cast. At this magnitude, the f64 addition rounds an exact odd integer upward
to an even integer. `docs/stdlib.md:352` promises fixed decimals rounded half up.

At `-O0`, `format_flt(out, 4503599627370497.0, 0)` produced
`4503599627370498`; expected `4503599627370497`. The program exited 0.
Evidence: `stdlib/F9.*` and `results.json`.

The isolated product fix `2f6321a7` applies cleanly. File issue draft F9 and
offer that fix.

## F10: Child stdin remains open during output wait

**FILE UPSTREAM.** The fork-baseline and upstream `src/process.cpp` and
`src/process.h` are byte-identical. `src/process.cpp:61` reads output before
line 68 joins the child. `third_party/subprocess/subprocess.h:1758` retains the
stdin writer; lines 1939–1942 close it only during join. A child that waits
for EOF cannot finish, so the parent cannot reach join. The API has no input
payload (`src/process.h:17–22`). Tool wrappers can reach it through
`ToolVersion`, `Build::Run`, and `RunGit`.

An external driver linked unchanged upstream `process.cpp` and `progress.cpp`.
The no-input-read control returned expected status 23 and five bytes. A child
that reads stdin before output reached its watchdog: status 124, zero bytes,
expected three. A child that writes 512 KiB before reading stdin also reached
its watchdog: status 124, 524288 bytes, expected 524291. Both failing drivers
exited 1. PID checks found no child left after each run. The three-second
watchdog is a failure bound, not a speed measurement. Evidence:
`process/check.*`, `process/f10-*`, `process/validation.json`.

The short standalone appendix reproduction was also compiled and run against
upstream: `started=1 code=124`, where `started=1 code=0` is expected.
The isolated product fix `fbe45cb6` closes and clears the unused stream before
reading output and applies cleanly. File issue draft F10 and offer that fix.
The platform run is Linux; no claim is made about an executed Windows test.

## F11: Printed commands do not quote literal wildcards

**FILE UPSTREAM.** The same buggy code is at upstream `src/process.cpp:240–242`.
The quote-trigger set omits `*`, `?`, and `[`. The contract at
`src/process.h:58–59` requires a shell to read the text back as the same
arguments. `src/build.h:77–79` uses this text for verbose and dry-run output.
Direct execution passes an argument vector and does not use shell expansion.

The fresh formatter emitted `set -- *.c`, `set -- ?.c`, and `set -- [ab].c`.
With only `a.c` and `b.c` in the fixture directory, Dash expanded each to two
arguments instead of one literal argument. Controls for `plain.c`,
`two words.c`, and an empty argument passed. All formatter and shell processes
exited 0; argument assertions failed. Evidence: `process/f11-*` and
`process/commands.json`. The short standalone appendix reproduction was also
compiled and run and printed `<a.c>` then `<b.c>`.

The isolated product fix `47f3be78` adds `*?[` to the quote-trigger set and
applies cleanly. File issue draft F11 and offer that fix without inherited
F10 changes. These tests establish the wildcard defect, not full quoting
correctness for every input or shell.

## Appendix: issue drafts for Joshua

These are drafts only. Each refers to upstream `master` at
`a108677d300cb0e8bbb842c35a353abe67a20c6c`. For the Goose examples, save the
code as `repro.goose` and use the freshly built upstream compiler. `$GOOSE`
is that compiler's absolute path; `$UPSTREAM` is the upstream checkout's
absolute path. For example, build with `cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release`
and `cmake --build build -j 2`. The equivalent command with external build paths is:

```sh
"$GOOSE" repro.goose -O0 --stdlib "$UPSTREAM/stdlib"
"$GOOSE" repro.goose -O2 --stdlib "$UPSTREAM/stdlib"
```

The examples and outputs below are ready to copy into separate issues. Include
the upstream commit and relevant command when copying a draft.

### Draft F1: Optimization changes the result of a function with a discarded expression

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `src/optimize_reassoc.h:122` accepts a discarded
expression as a return when it checks the min/max shape.

```goose
fn select_right(x: i32, y: i32) -> i32 {
    if x < y { x; }
    return y;
}
fn main() {
    var x: i32 = 1;
    for i in 1 {
        x = select_right(select_right(x, 2), 3);
    }
    print(x);
}
```

From the upstream root, with its compiler at `build/goose`, run:

```sh
build/goose repro.goose -O0 --stdlib stdlib
build/goose repro.goose -O2 --stdlib stdlib
```
Expected: `3` at both levels. Actual: `3` at `-O0`, `1` at `-O2`.
Both commands exit 0. The function always returns `y`; the `x;` statement
discards its value. The optimized run reports one reassociation.

Happy to send a pull request with the fix if that would be welcome.

### Draft F2: Qualified completion inserts an unqualified name

Tested on upstream commit `a108677d300cb0e8bbb842c35a353abe67a20c6c` with a clean Release build on Linux x86-64.

The problem is in `src/lsp_features.h:1763` and the other declaration cases at lines 1764–1772. `ScopeCompletions` asks for qualified names at line 1839, but `NamespaceCompletions` gives `out.Add` the bare leaf as insertion text. The writer emits that override at line 1738.

Create these two files in the same directory.

`helper.goose`:
```goose
namespace helper;
fn twice(x: i64) -> i64 { x * 2 }
```

`main.goose`:
```goose
import helper;
fn main() {
    let value = 1;
    helper::twice(value);
}
```

Start `goose lsp --stdlib /path/to/upstream/stdlib`, initialize it, and open `main.goose`. Send `textDocument/completion` for `main.goose` at the zero-based position `{ "line": 2, "character": 4 }`. Inspect the item with label `helper::twice`.

Expected: choosing the item inserts `helper::twice`.

Actual: the item has `"label": "helper::twice"` and `"insertText": "twice"`. Choosing it inserts a name outside its namespace. A control request after the explicit `helper::` prefix at `{ "line": 3, "character": 12 }` correctly offers and inserts `twice`.

A focused protocol check gives:
```text
label='helper::twice'; expected insertion='helper::twice'; actual='twice'; FAIL
label='twice'; expected insertion='twice'; actual='twice'; PASS
```

The same mismatch can affect the struct, enum, alias, and global declaration cases, which use the same bare-leaf override.

Happy to send a pull request with the fix if that would be welcome.

### Draft F3: Call hierarchy can return the graph from before an edit

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `AsksAboutDocuments`
at `src/lsp.h:118` excludes `callHierarchy/incomingCalls` and
`callHierarchy/outgoingCalls`. These requests can use the old analysis after
`textDocument/didChange`.

Start with an open document containing:

```goose
fn a() -> i64 { 1 }
fn b() -> i64 { 2 }
fn caller() -> i64 { a() }
```

1. Use `textDocument/prepareCallHierarchy` to obtain the items for `a`, `b`,
   and `caller`. The zero-based name positions are `(0,3)`, `(1,3)`, `(2,3)`.
2. Send `textDocument/didChange`, replacing `a()` with `b()` in `caller`.
   Keep the function names and positions unchanged.
3. Immediately query `callHierarchy/outgoingCalls` with the saved `caller`
   item, before background analysis runs. Test incoming calls of `a` and `b`
   in separate runs of the same sequence.

Expected: `caller` calls `b`; incoming calls of `a` are empty; incoming calls
of `b` include `caller`.

Actual: the requests return the old `caller -> a` graph. A later document
request settles analysis and makes the same saved items return the right graph.
I also reproduced this by passing the messages directly to the upstream
`Server::Handle` in order, with no background-analysis step or sleep between
the edit and query. All three stale-graph checks fail; the initial and settled
graph controls pass.

Happy to send a pull request with the fix if that would be welcome.

### Draft F4: Tail recursion changes an argument before preserving its earlier value

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `Rebinds` at `src/optimize_tre.h:192`
skips an argument that names its own parameter. A later argument can change
that parameter before the loop step finishes.

```goose
recursive fn keep_first(var x: i64, n: i64) -> i64 {
    let before_basecase = 0;
    if n == 0 { return x; }
    return keep_first(x, { x += 1; n - 1 });
}
fn main() { print(keep_first(7, 3)); }
```

From the upstream root, with its compiler at `build/goose`, run:

```sh
build/goose repro.goose -O0 --stdlib stdlib
build/goose repro.goose -O2 --stdlib stdlib
```
Expected: `7` at both levels. Actual: `7` at `-O0`, `10` at `-O2`.
Both commands exit 0. The first argument must keep its value before the
second argument increments `x`.

Happy to send a pull request with the fix if that would be welcome.

### Draft F5: Tail recursion includes an addition abandoned by an argument return

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `src/optimize_tre.h:286–289`
updates the accumulator before evaluating the recursive arguments.
`FoldReturns` at lines 363–373 then includes it in an early return.

```goose
recursive fn leave_arg(n: i64) -> i64 {
    let before_basecase = 0;
    if n == 0 { return 0; }
    return 10 + leave_arg({
        if n == 1 { return 100; }
        n - 1
    });
}
fn main() { print(leave_arg(2)); }
```

From the upstream root, with its compiler at `build/goose`, run:

```sh
build/goose repro.goose -O0 --stdlib stdlib
build/goose repro.goose -O2 --stdlib stdlib
```
Expected: `110` at both levels. Actual: `110` at `-O0`, `120` at `-O2`.
Both commands exit 0. At `n == 1`, the argument returns 100 before that frame's
recursive call takes place. Only the outer frame should add 10.

Happy to send a pull request with the fix if that would be welcome.

### Draft F6: Constant conversion skips the rounding of an f32 binding

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `src/optimize.h:223` copies the
literal payload unchanged, and the cast folder at lines 1307–1320 reads it
without first rounding it to the source f32 type.

```goose
fn main() {
    let x: f32 = 16777217.0;
    print(x as! i64);
    print((x as f64) == 16777216.0);
}
```

From the upstream root, with its compiler at `build/goose`, run:

```sh
build/goose repro.goose -O0 --stdlib stdlib
build/goose repro.goose -O2 --stdlib stdlib
```

Expected at both `-O0` and `-O2`:

```text
16777216
true
```

Actual at both levels:

```text
16777217
false
```

Both commands exit 0. The explicit f32 binding must round 16777217.0 to
16777216.0 before either conversion.

Happy to send a pull request with the fix if that would be welcome.

### Draft F7: UTF-8 iteration consumes an invalid continuation byte as part of a character

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `each_utf8` at
`stdlib/std.goose:1377–1379` does not check the continuation byte before
consuming a two-byte sequence.

```goose
import std;
fn main() {
    let invalid: u8[2] = [0xC2, 0x41];
    each_utf8(invalid) { print(it); };
    let valid: u8[2] = [0xC2, 0xA2];
    each_utf8(valid) { print(it); };
}
```

From the upstream root, with its compiler at `build/goose`, run:

```sh
build/goose repro.goose -O0 --stdlib stdlib
```
Expected output: `65533`, `65`, `162`, each on its own line.
Actual output: `129`, `162`. The command exits 0.
The malformed sequence should produce U+FFFD and leave ASCII `A` to be read
next. The valid cent-sign sequence is a passing control.

Happy to send a pull request with the fix if that would be welcome.

### Draft F8: Line input removes a carriage return at EOF without a newline

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `gs_os_read_line` at
`src/runtime/runtime_os.h:424` removes a trailing CR even when no newline
was consumed.

```goose
import std;
import os;
fn main() {
    var line: u8[>..] = [];
    print(read_line(line));
    for b in line { print(b); }
    print(read_line(line));
}
```

From the upstream root, with its compiler at `build/goose`, run with three
input bytes followed by EOF:

```sh
printf 'ab\r' | build/goose repro.goose -O0 --stdlib stdlib
```

Expected: `true`, `97`, `98`, `13`, `false`, each on its own line.
Actual: `true`, `97`, `98`, `false`. The command exits 0.
With `printf 'ab\r\n'`, the current output is correct. The documented rule
removes CR before a newline, so a CR at EOF should remain in the data.

Happy to send a pull request with the fix if that would be welcome.

### Draft F9: Fixed decimal formatting changes an exactly representable integer

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `format_flt` at
`stdlib/std.goose:1067` adds 0.5 before its integer conversion.

```goose
import std;
fn main() {
    var out: u8[>..] = [];
    format_flt(out, 4503599627370497.0, 0);
    print(out);
}
```

From the upstream root, with its compiler at `build/goose`, run:

```sh
build/goose repro.goose -O0 --stdlib stdlib
```
Expected: `4503599627370497`.
Actual: `4503599627370498`. The command exits 0.
The input is an exactly representable f64 integer within the i64 range, and
zero decimal places should leave it unchanged.

Happy to send a pull request with the fix if that would be welcome.

### Draft F10: RunProcess keeps child stdin open while waiting for output

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `src/process.cpp:61` waits for
output before joining. The parent stdin writer stays open until join in
`third_party/subprocess/subprocess.h:1939–1942`. A child that waits for EOF
therefore cannot complete.

Save this as `/tmp/repro-f10.cpp`:

```cpp
#include "includes.h"
#include "process.h"
int main(int argc, char **argv) {
    if (argc > 1) {
        std::thread([] {
            std::this_thread::sleep_for(std::chrono::seconds(3));
            std::_Exit(124);
        }).detach();
        return fgetc(stdin) == EOF ? 0 : 1;
    }
    auto r = goose::RunProcess({argv[0], "child"});
    printf("started=%d code=%d\n", r.started, r.code);
}
```

From the upstream root, compile and run:

```sh
c++ -std=c++20 -pthread -Isrc -Ithird_party/subprocess \
  /tmp/repro-f10.cpp src/process.cpp src/progress.cpp -ldl -o /tmp/repro-f10
/tmp/repro-f10
```

Expected: `started=1 code=0` when the child's unused input reaches EOF.
Actual on Linux: `started=1 code=124`. The child watchdog ends it after three
seconds because EOF never arrives. The parent command then exits 0.
The watchdog bounds the reproduction; it is not part of the product code.

Happy to send a pull request with the fix if that would be welcome.

### Draft F11: Printed command text expands literal wildcard arguments

On upstream `a108677d300cb0e8bbb842c35a353abe67a20c6c`, `CommandLineText` at
`src/process.cpp:240` does not include wildcard characters in its quote checks.
Its contract in `src/process.h:58–59` says a shell can read the text back as
the same arguments.

Save this as `/tmp/repro-f11.cpp`:

```cpp
#include "includes.h"
#include "process.h"
int main() {
    auto text = goose::CommandLineText({"set", "--", "*.c"});
    puts(text.c_str());
}
```

From the upstream root:

```sh
c++ -std=c++20 -pthread -Isrc -Ithird_party/subprocess \
  /tmp/repro-f11.cpp src/process.cpp src/progress.cpp -ldl -o /tmp/repro-f11
work=$(mktemp -d)
touch "$work/a.c" "$work/b.c"
cd "$work"
command_text=$(/tmp/repro-f11)
sh -c "$command_text; printf '<%s>\n' \"\$@\""
```

The formatter emits `set -- *.c`.
Expected shell output: one line, `<*.c>`.
Actual with Dash on Linux: `<a.c>` and `<b.c>` on separate lines.
The formatter and shell exit 0. `?.c` and `[ab].c` also expand in the same way.
Direct `RunProcess` execution uses argv and is not affected; this is a defect
in reusing printed command text.

Happy to send a pull request with the fix if that would be welcome.

## Checkpoints and final checks

Initial scope: `32c98014`. Library source/patch checks: `401d8997`.
Process execution evidence: `478ca36b`. Ten findings and issue drafts:
`8f1ad46f`. Further checkpoints are in this
branch's history. The final report does not try to include its own commit ID.

Final validation: all eleven findings have a FILE UPSTREAM verdict and a
separate issue draft. The drafts contain a title, exact upstream location,
reproduction, expected and actual behavior, and the requested closing offer.
No issue or pull request was filed. The upstream checkout is still clean;
only this report changed on the audit branch. Source snippets match the
executed fixtures, all shell blocks pass `bash -n`, and the final F11 shell
command reproduces the recorded result. The compiler hash is unchanged.
Fixes have not been applied or validated as part of this audit.
