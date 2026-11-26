# Goose static bug hunt, round 3

Status: review in progress.

Source baseline: `67ad0726167292029f3dce9c28e370db48e625cc`.
Branch: `hunt/astra-goose-burn1`.

## Method and limits

This round uses static source review only. No compiler, generated program,
build, test suite, benchmark, or timing measurement is run. Proposed repros
are for a later verification wave. No product code changes are allowed.

The repository root has no `AGENTS.md`. The instructions supplied by the user
apply. No Claude model is used. At most eight GPT-6.1-Sol workers, each with
high reasoning, review separate areas. The parent checks the source evidence
before it accepts a finding.

## Prior work excluded

Round 1 source: `hunt/astra-goose-r1:BUG_HUNT_REPORT.md`.
Round 2 source: `hunt/astra-goose-r2:docs/hunt-astra-goose-r2.md`.

- F1 to F11: min/max reassociation, tail recursion rewriting, f32 constant
  casts, LSP completion and call hierarchy, UTF-8 iteration, line input,
  fixed decimal formatting, and process wrappers.
- R1 to R12: repeated checks of array equality, inferred struct fields, and
  pending-array arguments; block parameter reference inference and generic
  slice joins; TinyCC mixed-struct SysV ABI; false while exit narrowing;
  unreachable break values; large unsigned literal joins; composite relative
  reference equality; const enum mode changes; forward const alias chains.
- Benchmark tooling and active fix-wave changes are outside this review.

## Assigned areas

1. Bounds analysis and its transfer rules.
2. Inlining, AST cloning, and constant propagation outside prior fix areas.
3. Code generation for frames, stack restoration, and scope cleanup.
4. Layout conversion, serialization construction, and builder runtime.
5. Reference type checks, type layout invariants, and valid-input edges.
6. Regex parsing, automata construction, and matching.
7. JSON parsing, number conversion, and writing.
8. C type emission, native layout contracts, and platform representation.

## Findings

Static evidence is not an executed reproduction. The findings below have
been checked against the baseline source by the parent reviewer.

### R3-01: JSON exponent truncation changes an exact one into zero

Severity: medium. Evidence: static source trace; reproduction not run.

Primary location: `stdlib/json.goose:586-588`. Related locations:
`stdlib/json.goose:515-517`, `547-563`, `677-684`, and `839-845`;
`stdlib/std.goose:1532-1540` and `1550-1557`.

The exponent scanner consumes every digit but stops updating its numeric
value once that value reaches 100000. It supplies the shortened exponent
as an exact value. A long fractional part can cancel the real exponent,
so a large exponent alone does not establish overflow or underflow.

For `0.`, followed by 999999 zero digits, followed by `1e1000000`, the exact
value is `10^-1000000 * 10^1000000`, or one. The general number scanner counts
1000000 fractional digits. The exponent scanner returns 100000, so the
combined exponent is -900000. `float_text::significant` returns mantissa 1,
one taken digit, and no dropped digits. `float_text::nearest` then returns
zero at line 1556. Both public parser paths accept the full text.

This violates the correctly rounded `Num` contract in
`docs/stdlib.md:990-999`. The input is valid JSON and its value is finite and
exactly representable. No invalid bytes, integer overflow, or unsupported
internal API call is required. The API gives no number-length limit.

Proposed reproduction for the verification wave:

```goose
import std;
import json;

fn main() {
    var text: u8[>..] = [];
    text.append("0.");
    for i in 999999 { text.push('0'); }
    text.append("1e1000000");

    var r = json::reader(text);
    let v = json::read_number(r);
    let complete = json::finish(r);
    print(v == 1.0, " ", complete);

    var doc: json::Node[>..] = [];
    var decoded: u8[>..] = [];
    let root, err = json::parse(text, doc, decoded);
    guard root else { abort(err); }
    let w, numeric = json::as_f64(root);
    print(w == 1.0, " ", numeric);
}
```

Expected: two lines of `true true`. Source prediction: two lines of
`false true`, with both parsed values equal to positive zero. The public
call forms match `test/stdlib/stdlib_json.goose:78-89`. Its existing long
decimal tests at lines 229-230 use much smaller exponents. Agreement between
the two parsers cannot detect this defect because they share the scanner.

Suggested fix: preserve the exponent until it is combined with the decimal
position. If it exceeds the integer range, keep that fact and classify the
result using the input's digit counts. Another fixed exponent limit only
moves the defect. The same pattern in `stdlib/std.goose:1191-1197` affects
`parse_flt`; this is related scope, not another counted finding.

Future checks should cover both JSON APIs, positive and negative values,
exponent signs, ordinary short inputs, and the shared `parse_flt` path if it
changes. The scanner is performance-sensitive; keep its scan linear and
avoid per-digit allocations. No implementation change or measurement was
made in this round.

### R3-02: Recursive array references emit an incomplete C element type

Severity: medium. Evidence: static source trace; reproduction not run.

Primary locations: `src/codegen_types.h:532-543`, `547-560`, `580-585`,
and `629-653`. Field emission calls this code at lines 656-675.

Proposed reproduction, first at `-O0`:

```goose
struct Node { children: Node[1]&? }
fn main() {
    var node = Node { children: null };
    print(node);
}
```

Expected: compile and print the node with its null child reference.
Source prediction: C compilation fails because the array element type is
incomplete. The relevant declaration order is equivalent to:

```c
typedef struct Node_g Node_g;
typedef struct { Node_g e[1]; } a1_Node_g;
struct Node_g { a1_Node_g *children_g; };
```

`CT(Node)` marks the type as defined before it builds its fields, so that
reference cycles terminate. The body is still held in a local string.
For a reference, `CT` asks only for a name if the pointee is `StructLike`.
A fixed array is not in that set, so it requests the complete array type.
The array requests `CT(Node)`, which returns only the name because the type
is already marked. The array body is then emitted before the node body.
C needs a complete element type for that array, even though Goose needs
only a pointer to the array wrapper at this point.

This is a valid reference cycle, not containment by value. The checker
defers reference-pointee validation while building the struct
(`src/typecheck_types.h:90-127`, `674-676`), then validates the array after
the fixed-size node is complete (`222-232`, `644-654`, `682-691`).
`test/typing/adt_self_references.goose:1-6` states this rule and covers
related self references and recursive slices. The array length is one,
so zero-size restrictions do not apply.

Suggested fix: make fixed and static-capacity limited array wrappers named
C structs that can be forward-declared. Delay their definitions until
their by-value element dependencies are complete. Future checks should
cover this case, a plain self reference, a non-recursive array reference,
a limited-array reference, and both first-use orders. No code was changed.

### R3-03: A size-helper name can conflict with an ordinary function

Severity: medium. Evidence: static source trace; reproduction not run.

Primary location: `src/codegen_types.h:728-739`. Name allocation:
`src/codegen_types.h:357-381` and `src/codegen_frames.h:90-101`.
Reachable caller: `src/codegen_render.h:165-190`.

Proposed reproduction, at `-O0` to keep the ordinary function call:

```goose
struct Record { xs: i64[] }
fn gs_size_Record() -> i64 { 9 }
fn main() {
    var rows: Record[>..] = [];
    rows.push(Record { xs: [1] });
    print(rows);
    print(gs_size_Record());
}
```

Expected: compile, print the row, and print `9`. Source prediction: C
compilation fails with conflicting function declarations equivalent to:

```c
static int64_t gs_size_Record_g(void);
static int64_t gs_size_Record_g(const uint8_t *p);
```

`CollectSpecs` allocates the ordinary function name with `Unique` after
`Sanitize` adds `_g`. `Record` is variable-size and has mangle `Record_g`.
Rendering its grow-only array walks byte elements. Advancing the cursor
calls `SizeX`, then `SizeFn`, for that record type. `SizeFn` constructs
`gs_size_` plus the mangle directly. It neither consults nor reserves the
shared name set. Its prototype and definition therefore conflict with
the already allocated function name. The rendering helper itself uses
`Unique` and stores the result (`src/codegen_render.h:371-379`), which
shows the required naming pattern.

`gs_size_Record` is a valid ordinary identifier. The `gs_` restriction in
`src/typecheck_calls.h:2678-2679` and `docs/goose_spec.md:3400-3402` applies
to exported C symbols, not ordinary Goose functions. This program uses
neither exports nor composite equality.

Suggested fix: allocate the size-helper name through `Unique` once per
mangle and store the chosen name for later requests. Future checks should
prove the C conflict first, then verify the row and `9` output. Include
type-name conflicts and repeated helper requests. No code was changed.

### R3-04: Export wrappers omit the internal large-value convention

Severity: medium. Evidence: static source trace; reproductions not run.

Primary location: `src/codegen_emit.h:987-1015`. Internal convention:
`src/codegen.h:278-280`; `src/codegen_frames.h:103-106`, `260-264`,
`319-323`, and `350-376`. Normal argument adaptation:
`src/codegen_calls.h:208-212`.

Proposed argument reproduction:

```goose
export fn first(a: i64[513]) -> i64 { a[0] }
fn main() {}
```

Proposed return reproduction, in a separate file:

```goose
export fn make() -> i64[513] { [7; 513] }
fn main() {}
```

Expected: both compile with the public by-value C interface. A C caller
can pass the array to `first`, and `make` returns an array filled with 7.
Source prediction: both produce invalid C calls inside the wrappers.

The array is 4104 bytes, above the backend's 4096-byte native-value limit.
An internal large fixed parameter is a pointer. Ordinary calls save a
private value and pass its address. The export wrapper instead declares
the public value and passes it through `PushArg`, which forwards this
array unchanged. It passes a struct value to a pointer parameter.

A large fixed return is excluded from the internal C return slot. It
becomes an output-pointer parameter and the internal C return type is
`void`. The export wrapper allocates no result slot and supplies no output
pointer. It emits `return internal(args)` anyway. If the internal function
also needs the stack index, that does not supply the missing result slot.

These types pass the explicit export checks at
`src/typecheck_calls.h:2540-2577` and `2715-2742`: fixed arrays of `i64`
are flat, and those checks set no copy-size limit. The public by-value
contract is stated in `docs/goose_spec.md:3373-3385`. The internal threshold
does not change that contract. Exports remain live without a Goose caller
(`src/optimize.h:252`) and are not inlined (`src/optimize.h:510`). This
failure is in generated C argument types, not the earlier TinyCC mixed
integer/float ABI finding.

Suggested fix: pass the address of each large public by-value parameter to
the internal function. For a large result, provide a typed result slot in
the required output-parameter position, then return its value. Preserve
the stack-index argument order. Future checks should cover both directions,
a function with both directions, arrays at 4096 and 4104 bytes, and a large
flat struct. Check first and last elements from a C caller. No code was
changed or performance measured.

### R3-05: Recursive reentry overwrites a pending long-distance result

Severity: medium. Evidence: static source trace; reproduction not run.

Primary location: `src/codegen_stmts.h:1081-1092`. Shared result channels:
`src/codegen_stmts.h:1112-1127`. Target entry and catch:
`src/codegen_emit.h:579-597` and `src/codegen_calls.h:450-480`.

Proposed reproduction:

```goose
recursive fn pair(n: i64) -> i64, i64 {
    leave(n);
    return -1, -1;
}

recursive fn leave(n: i64) {
    if n == 0 { return 20, 30 from pair; }
    return 10, reenter(n - 1) from pair;
}

recursive fn reenter(n: i64) -> i64 {
    let a, b = pair(n);
    return a + b;
}

fn main() {
    let a, b = pair(1);
    print(a, " ", b);
}
```

Expected: `10 50`. Source prediction: `20 50`, including at `-O0`.

`GenFromReturn` sends each fixed result directly to a thread-local channel
before evaluating the next result. There is one channel per target
specialization and result index, not one per active call. The outer
`leave` stores 10 in channel zero, then calls `reenter(0)` for its second
result. The inner `pair(0)` catches `20, 30`, leaving 20 in channel zero.
`reenter` returns 50. The outer return writes that value to channel one,
then the outer catch reads the stale 20 from channel zero.

Target entry saves result-location pointers and nonfixed destination
pointers. It skips ordinary fixed result values. Nothing restores the
pending 10. The outer propagation flag has not yet been set during the
inner call, so this case does not depend on the forbidden use of a
long-distance return inside a deferred body.

The language specifies left-to-right evaluation and the innermost active
return target (`docs/goose_spec.md:198-210`, `3131-3174`). The checker
reuses the in-progress specialization on a recursive back edge
(`src/typecheck_calls.h:1660-1678`, `1696-1714`). Its target and need rules
permit this call graph (`2485-2519`, `3599-3646`). All cycle values are
fixed-size, so the nonfixed storage restriction at lines 2078-2095 does
not reject the case. Existing recursive and multi-result return tests do
not combine a pending first result with reentry during a later result.

Suggested fix: keep fixed results in local storage until every result
expression completes, then publish the values to the propagation channels.
Check the multi-result forwarding path too. Future verification should
assert both results at `-O0` and `-O2`, with a control that computes the
reentrant call into a local before starting the outer return. No code was
changed or performance measured.

### R3-06: Inlined returns expose the assignment target before cleanup

Severity: medium. Evidence: static source trace; reproduction not run.

Primary locations: `src/codegen_stmts.h:654-662` and
`src/codegen_nodes.h:1218-1228`. Caller destination and inline exit:
`src/codegen_nodes.h:938` and `688-717`. Ordinary return contrast:
`src/codegen_stmts.h:987-990` and `1039-1044`.

Proposed reproduction:

```goose
var result: i64 = 0;

inline fn value() -> i64 {
    defer result = 99;
    return 7;
}

fn main() {
    result = value();
    print(result);
}
```

Expected: `7` at both optimization levels. Source prediction: `7` with
Goose inlining off at `-O0`, but `99` when inlined at `-O2`.

An ordinary scalar return saves 7 in a private temporary, runs deferred
cleanup, and returns the saved value. The caller then assigns 7. The
inlined path instead gives the caller's global lvalue directly to the
inline body's destination. `GenExitValue` writes 7 to the global, then
`EmitExitRestores` emits the deferred write of 99. Control reaches the
inline exit label with no final copy to restore the returned 7.

The deferred global assignment is permitted by the rules in
`docs/goose_spec.md:2397-2436`. It neither leaves the deferred body nor
names a local returned by name. Fixed values use copy semantics and plain
overwrite assignment (`1088-1098`, `1312-1321`). The result must not change
with inlining (`3467-3471`). `Optimizer::Scan` permits this function to be
inlined (`src/optimize.h:504-534`), and its `inline` marker passes the size
test (`782-789`). The nonempty defer keeps the body from becoming a plain
literal expression (`825-855`).

Suggested fix: hold the inlined fixed result in a private destination,
complete cleanup, then copy it to the caller's observable target. Preserve
the separate rules for nonfixed and location-dependent results. Future
checks should compare `-O0` and `-O2`, and cover explicit returns, tail
results, and targets reached through references or captured variables if
the fix touches those paths. `test/codegen/defer_exits.goose:85-91` already
checks saved local returns, but not this alias between the caller's target
and a deferred write. No code was changed or performance measured.

### R3-07: Frame cleanup can use a tail base before initialization

Severity: medium. Evidence: static initialization and cleanup trace;
no runtime failure is claimed.

Primary locations: `src/codegen_stmts.h:762-765` for owning locals and
`src/codegen_values.h:857-860` for temporaries. Initialization order:
`src/codegen_construct.h:1285-1298` and `1314`. Restore registration and
use: `src/codegen_frames.h:853-856` and `774-788`.

Both declaration paths emit an uninitialized frame object and register
its innermost tail's `.base` expression as the stack restore address.
`SaveBase` stores the expression, not the original address. Literal
construction evaluates fixed prefix fields before it initializes the
resizable tail's base. An exit during this earlier work can therefore
reach cleanup before that base has a value. A surrounding control
expression can also exit before literal construction starts.

`BindLocal` registers the cleanup before calling `GenConstruct`
(`src/codegen_stmts.h:677-680`). Exit emission consumes the registered
expression (`src/codegen_stmts.h:419-429`). The corresponding temporary
path is used by by-value frame arguments (`src/codegen_calls.h:176-184`).
Declaration hoisting does not initialize an uninitialized object
(`src/codegen_emit.h:464-480`).

This violates the invariant that every cleanup address has been initialized
to a valid stack watermark on every path that uses it. Frame objects with
a fixed prefix and a resizable final array are supported
(`src/typecheck_types.h:86-123`). Initializers are ordinary checked values
(`src/typecheck_exprs.h:3084-3093`), and control expressions may leave an
enclosing scope. This is not the previous R7 defect, which recorded a
false exit from an already-returned break value.

Proposed minimal verification is a generated-code invariant check for an
owning frame local and a frame temporary: confirm that the recorded
restore address has a dominating initialization before any initializer
work or cleanup edge. Compare with the ordinary grow-array header path
at `src/codegen_stmts.h:767-768`, which initializes its base before
registering it. Expected: every restore uses the entry watermark. Current
source: the frame paths register a field that has no such initialization.
Use this non-executing check before any runtime verification; an output-only
check cannot reliably detect an indeterminate address.

Suggested fix: initialize the innermost tail base from the current top
at local or temporary declaration, or save the entry top in an independent
pointer. Setting it to null does not preserve the watermark. Cover both
declaration paths, nested frame tails, and control expressions outside the
literal. A fix only in `GenFrameObjLit` would miss those outer expressions.
The affected allocation paths are performance-sensitive in loops; the
repair should not need element-count work or heap allocation. No fix or
measurement was made.

## Coverage record

- JSON: the worker read all of `stdlib/json.goose`, the shared numeric
  helpers and power table in `stdlib/std.goose:1435-2127`, `parse_flt`, the
  table generator, JSON docs and tests, and the runtime float formatter.
  The parent checked the accepted finding's scanner, rounding, and public
  API paths. No separate writer or table defect was established. No table
  generation, exhaustive numeric check, or program execution was done.
- Regex: the worker read all of `stdlib/regex.goose`, its API docs, the
  dedicated test and expected output, and the byte-set/search helper
  contracts. Review covered ordered DFA construction, state numbering,
  prefix and inner-byte filters, reverse start recovery, empty matches,
  capture restoration, and replacement. No strong new defect was found.
  The documented regex restrictions were not counted as defects. Native
  byte-search implementations and exhaustive automata equivalence were
  not checked. A no-finding review does not prove the module correct.
- C types and emission: the worker read `src/codegen_types.h:1-858`, all
  of `src/codegen_render.h`, the export and header paths, function naming
  and signatures, relevant call and local storage paths, type-validity
  checks, and `src/native.h:1-340`. The parent checked each accepted
  finding's type rules and emission path. SIMD emission, the full native
  build path, and platform execution remain outside this coverage. Empty
  field restrictions and unsupported pointer widths were not findings.
- Inlining and cloning: the worker read all of `src/clone.h` and
  `src/optimize_basecase.h`, the inliner and checked-tree copy paths,
  storage and variable maps, and related tests and checker paths. No
  separate strong finding was established. Automatic nested format hooks
  are rejected by the checker, and explicit calls follow ordinary mapping.
  A logical-optional simplification concern conflicts with the documented
  bool-only operand rule and is not counted.
- Reference type checks: the worker read all of `src/typecheck_types.h`
  and `src/type_queries.h`, substantial lvalue/provenance, initializer,
  store, and array builtin paths, and selected docs and tests. No strong
  finding was established. The broad variant match in `MaySameType` is
  an unverified precision risk, not a counted defect. Full interprocedural
  store and shrink-summary replay remains outside this coverage.
- Frames and cleanup: the worker read all of `src/codegen_frames.h` and
  `src/codegen_stacks.h`, plus return, inline destination, defer, and
  recursive-target integration. The parent checked both accepted return
  findings against the emitter and type rules. Nonfixed reentrant result
  channels were not proved and are not counted. Forbidden long-distance
  calls in deferred bodies were excluded.
- Layout and construction: the worker read all of
  `src/codegen_construct.h`, relevant layout adapters, frame allocation,
  valid-value serialization, return routing, cleanup, and runtime stack
  definitions. The parent checked the accepted initialization invariant.
  Nested resizable elements and pads after a resizable tail are expressly
  rejected; neither is a finding. The full runtime and OS stack handling
  were not audited.
- The bounds-analysis review is in progress.
