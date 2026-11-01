# Compile-time functions: scalar v1 trim

Status: proposed, design only, following the owner's direction to reduce
machinery before implementation. This supersedes the v1 scope and estimate in
[compile_time_functions.md](compile_time_functions.md); that document remains
the full proposal. No compiler build or implementation is authorized here.

Source anchors below refer to `f48d26c2`, the base of this branch and the local
master inspected for this revision. The window trim was read from
`design/window-views` at `aeb9be82`: its document is absent from this local
master. Follow its discipline of removing mechanisms, not merely shortening
implementations. The owner's reported 167-line landed window implementation
is a comparison point, not a measured size for this unimplemented feature.

## 1. The smallest useful slice

**Recommend compile-time-only scalar expression functions, evaluated by the
existing integer and boolean constant evaluators.** Keep `const fn`, but give
it a smaller contract: a fixed scalar signature and one return expression.
There is no statement interpreter, aggregate value interpreter, derived-build
namespace, general dependency service, or runtime version of the function.

Both Slipstream outcomes survive: a NEED flag computed from independent FACT
inputs, and a fixed width table plus record size computed from field maxima.
The table is assembled by ordinary array syntax from named scalar results.
V1 does not consume an array of layout structs or return an array from a
function. That generalization caused much of the original machinery.

The proposed compiler footprint is **340–520 added or changed compiler lines**,
versus 1,600–2,650 in the full proposal. This is an estimate, not a claim of
167-line equivalence. Function declaration checks and parameter binding are
real work even after removing interpretation of statements and aggregates.

### Syntax and deliberately narrow semantics

```goose
const fn needs_edges(edges: bool, paths: bool) -> bool {
    return edges || paths;
}
const NEED_EDGES: bool =
    needs_edges(build::FACT_BUILD_EDGES, build::FACT_BUILD_PATHS);
```

A marked declaration is top-level, uniquely named in its namespace, nongeneric,
and has explicit **bool or u64** parameters and one bool or u64 result. Require
these literal type spellings in v1; no aliases, qualifiers, inferred signatures,
parameter defaults, overloads or modifiers. Each body has exactly one `return
expression;`. An expression may contain literals, parameters, existing scalar
arithmetic/bitwise/boolean/comparison operators, direct calls to other marked
functions, and `if condition { expression } else { expression }`. Branch blocks
have no statements; require both arms. No casts inside marked bodies. Integer
literals in marked bodies are fitted to u64; negative literals are rejected.
Operators require matching scalar kinds; arithmetic is u64, comparisons return
bool, boolean operators require bool, and both if arms have the same kind.

Free value names in a body are forbidden, including globals and `build::`
names. Pass all inputs as arguments. Callee names resolve in the declaration's
namespace using the existing function map. This prevents hidden configuration
and layout dependencies, and makes a tiny scalar kind check sufficient: it
never needs generic specialization, a struct layout or ordinary function flow
checking. Unused marked functions still have their signatures and expression
shapes checked; ordinary if arms are both checked for eligibility and types.
Only the chosen arm is evaluated for values. Keep the existing constant
boolean evaluator's eager validation/evaluation of both `&&` and `||` operands.

These are compile-time functions only. Runtime arguments, function values,
exports and calling one through a runtime wrapper are errors. A program reads
named scalar constants or an assembled table instead. An ordinary runtime
call to a pure-looking `fn` does not qualify for evaluation.

### Where calls are accepted

Keep the existing `ConstBool` and `ConstIntValue` entrypoints, adding marked
call dispatch to each. Their existing consumers receive scalar results:

* `const if` in bodies, fields and constructors accepts computed bools.
* Array sizes, capacities, fill counts and integer patterns accept computed
  integers, retaining their existing fitting and range rules.
* Integer `const for` sources already route through `ConstIntValue`; no new
  source kind or boolean/string expansion adapter is added.
* Explicitly typed scalar **global const initializers** containing a marked
  call are evaluated and replaced with scalar literals before normal checking.
  This is the sole added materialization context. Store results as bool or u64.

Ordinary local initializers, array elements, field defaults and runtime
expressions do not accept direct marked calls. Refer to the named scalar
constant instead. Existing constant-expression arguments may use CLI inputs
and eligible immutable globals; a caller's runtime local cannot masquerade as
a same-named global. No `comptime` expression is necessary. No source declaration
in `build` is allowed, and CLI definitions remain independent inputs.

## 2. Machinery audit

REUSED means an existing representation or algorithm remains responsible for
that job; adapter edits are still counted in §5. REPLACED means the original
mechanism is removed in favor of the stated smaller path, sometimes no feature
at all. NEW identifies the irreducible addition and its bounded purpose.

| Full design machinery | Verdict | Trimmed implementation and Slipstream reason |
|---|---|---|
| General typed evaluator and instruction dispatch | **REPLACED** | Extend the two scalar constant evaluators with calls and expression-if; no VM, statement dispatch or evaluated program tree. |
| Scalar arithmetic, widths, comparisons and overflow | **REUSED** | `ConstIntValue`, `ConstBool`, numeric fitting and `FoldIntOp` own semantics; no new arithmetic implementation. |
| Function marker, metadata and dump spelling | **NEW and unavoidable** | `const fn` lookahead plus one `SFunction` flag distinguishes explicitly eligible helpers. |
| Whole-function purity/flow checking | **REPLACED** | One expression-shape/kind walk over bool/u64 nodes; prohibit statements and free values rather than analyzing their effects. |
| Parameter frames and call binding | **NEW and unavoidable** | A bounded stack of scalar bindings; arguments evaluate once in the caller, then bind to the declared kinds. |
| Loops, mutable locals, assignment, break/continue | **REPLACED** | None; the width calculation uses six fixed expression helpers. No mutable evaluation store. |
| General dependency graph and unseen/checking/ready/failed states | **REPLACED** | Existing global-initializer visiting sets plus the active call stack. Closed scalar signatures/bodies cannot depend on layouts. |
| Global constant lookup, forward global references and cycles | **REUSED** | Existing name lookup and initializer recursion remain in charge; share the visiting set across arguments, never restart it at a call. |
| Recursion/call-cycle service | **REPLACED** | Reject a callee already on the active stack; no stored call graph, SCC pass or recursive execution. |
| Derived `build::` declarations, registration and collision policy | **REPLACED** | Ordinary source `const NEED_EDGES` and width constants; no new namespace exception or CLI precedence. |
| Aggregate/string value arena, copying and lifetime rules | **REPLACED** | None in evaluation. Ordinary runtime array syntax assembles scalar constants; no function returns arrays or strings. |
| Fixed array and struct interpreter operations | **REPLACED** | Name each field maximum and computed width; explicit table entries preserve field order. No indexing/layout queries during evaluation. |
| `comptime` intrinsic | **REPLACED** | A scalar global const is the explicit place to force/materialize a result. |
| Existing bool/integer constant contexts | **REUSED** | The same entrypoints and consumer checks; add calls rather than a new constant-context registry. |
| Scalar global-call materialization | **NEW and unavoidable** | Early normalization to `BoolLit`/typed `IntLit` makes named results available to ordinary code and table initializers. |
| Computed string consumers, aggregate indexing in constants, general default evaluation | **REPLACED** | No new support; neither worked example needs it. |
| Separate compile-time/runtime function specializations and liveness | **REPLACED** | Marked functions never get runtime specializations; reject escaped calls instead of maintaining two function implementations. |
| Literal storage and table code generation | **REUSED** | Existing scalar literal/global and array codegen; no new C emitter or runtime ABI. |
| Full diagnostics framework and evaluation backtraces | **REUSED** | Existing source locations and related diagnostics; add bounded call-site notes and specific errors, not another report system. |
| Step/memory budgets and aggregate allocation accounting | **REPLACED** | One scalar node-visit counter and a bounded call stack; there are no aggregate allocations or loops to account for. |
| New limit enforcement | **NEW and unavoidable** | Bound expression branching/call work even without recursion; charge each evaluator visit during a marked request. |
| Memoization, cached costs and persistent cache | **REPLACED** | No evaluation cache. Small scalar requests can be recomputed. |
| Configuration cache invalidation and LSP evaluation service | **REPLACED** | No separate service or retained result map; use the compiler's checking path for each source/configuration snapshot. |
| Specialized LSP navigation/exemplars | **REPLACED** | Keep source declarations and call locations; skip ordinary runtime exemplars for marked functions. New hover/value UI is deferred. |
| Acceptance driver and configuration regressions | **REUSED** | Existing fixture and conditional-compilation test patterns; new cases are required, separately budgeted. |

### Source boundaries actually inspected

* [`src/parser.h:511`](../../src/parser.h#L511) separates function and variable
  declarations; [`src/parser.h:819`](../../src/parser.h#L819) parses functions.
  [`src/ast.h:1514`](../../src/ast.h#L1514) holds `SFunction` metadata.
  Reuse these, not a second declaration AST or function registry.
* [`src/typecheck_exprs.h:2653`](../../src/typecheck_exprs.h#L2653) evaluates
  integer literals, build inputs, global initializers and operators; its
  `visiting` set diagnoses initializer cycles. Lines 2674–2697 apply declared
  widths and record constant reliance. Parameter binding is an added case,
  not evidence that calls already work.
* [`src/typecheck_expansion.h:89`](../../src/typecheck_expansion.h#L89) evaluates
  bools and comparisons; [`src/ast.h:194`](../../src/ast.h#L194) implements
  integer folding, including unsigned wrap and masked shift counts. Keep those
  rules; do not introduce the full proposal's potentially different shift policy.
* [`src/typecheck_exprs.h:2588`](../../src/typecheck_exprs.h#L2588) rejects
  caller-local constant names; [`src/typecheck.h:911`](../../src/typecheck.h#L911)
  walks constant expression names. Extend that walk through actual call
  arguments and if arms, and separately validate the callee name's shadowing.
* [`src/typecheck_expansion.h:200`](../../src/typecheck_expansion.h#L200) already
  constructs an early checker for conditional fields;
  [`src/resolve.h:226`](../../src/resolve.h#L226) invokes that selection before
  active field type resolution. Closed bool/u64 function signatures need no
  new layout resolution phase.
* [`src/typecheck_expansion.h:271`](../../src/typecheck_expansion.h#L271) already
  materializes scalar expansion constants, with typed integer literals at
  lines 287–304. Reuse that representation, not an aggregate constant node.
* [`src/typecheck_calls.h:52`](../../src/typecheck_calls.h#L52) resolves named
  calls; [`src/typecheck.h:3584`](../../src/typecheck.h#L3584) builds exemplars.
  Reject marked runtime calls and skip those exemplars before specialization.
* [`src/codegen_frames.h:319`](../../src/codegen_frames.h#L319) collects live
  function specializations; [`src/codegen.h:1553`](../../src/codegen.h#L1553)
  emits their prototypes/bodies. No specialization means no marked helper code.
* [`src/typecheck.h:588`](../../src/typecheck.h#L588) and
  [`src/typecheck.h:609`](../../src/typecheck.h#L609) build source-located errors
  with related locations. Add call-site notes to this representation.

## 3. Pipeline, bounds and exclusions

After parsing/registering declarations, validate marked signatures and body
shapes. Record only the marker and existing declaration references. Resolve
unique marked callees from the already populated namespace maps. Forward
function declarations work; there is no source-order requirement.

Use a parameter environment belonging to the current marked call. On entry,
evaluate each actual argument in the caller's environment, including existing
constant-global dependencies, then bind the scalar result with its declared
kind. A callee body can read only its own parameters. Body type validation is
structural, not evaluation with dummy zeros; dummy zeros would spuriously
fail divisions and conceal branch type errors. Both ordinary if arms must be
well typed; evaluate only the selected arm. Share the same underlying integer
folding helpers and preserve typed u64 results, including the high bit.

Normalize scalar global const initializers containing marked calls before
ordinary global checking. Early const-if/size requests may evaluate their source
initializers on demand before that normalization, using the same evaluator.
The initializer visiting set crosses those calls. With free values and layout
operations banned in bodies, the only dependencies are ordinary scalar argument
expressions and function calls: there is no type/layout dependency graph.
Retain the source initializer for dumps and diagnostics, with its evaluated
literal on the checked path. Never overwrite the only source copy or reuse a
checked result for another configuration. This small source/checked separation
is budgeted; it is not a memoization or LSP cache subsystem.

A root marked evaluation is limited to **10,000 expression visits**, **32 active
calls**, and **16 parameters per marked declaration**. Nested calls and global
argument evaluation share the request counter; no resets on nested entry.
Reject a repeated active function immediately. An unselected expression arm
may contain a well-typed self-call, but taking that call is an error: v1 does
not promise a static whole-graph recursion ban. Charge node visits even when
calls branch exponentially. This bounds scalar work without heap accounting
or a termination proof. Exceeding a bound is a compile error, never fallback.
No new cache means no warm/cold cost rule. Shape checking is a normal source
walk; the new counter protects evaluation, not arbitrary input-file size.

Preserve current const-if behavior outside marked bodies: both branches parse,
only the selected branch is checked/emitted, including at O0. Do not add
`const if` inside the expression-only marked body; use expression `if` there.
Marked declarations cannot be nested in conditional bodies. No changes to
defer grammar, generic field conditions or conditional layout rules are needed.

| Disposition | What survives or leaves v1 | Slipstream reason |
|---|---|---|
| Survives | Marked scalar functions, direct acyclic executed calls, expression if | Enough to express a flag relation and bounded bit-width decision tree. |
| Survives | Existing scalar constant consumers and ordinary named constants | Flags still select facts; computed size still fixes the record extent. |
| Survives | Ordinary fixed array storage outside evaluation | The consuming code still receives the width table. |
| Survives | Deterministic numeric rules, bounded evaluation, source errors | Build results must be reproducible and failures actionable. |
| Cut | Derived `build::` namespace and aggregate build values | Source constants remove derived CLI inputs without changing namespace rules. |
| Cut | `comptime`, new context registry, arbitrary call folding | Scalar global const declarations provide the required bridge. |
| Cut | Runtime/compile-time dual use and separate specialization records | Both examples need build-time helpers only. |
| Cut | General dependency service, cache and cache-cost accounting | Closed scalar expressions require only existing initializer guards and a call stack. |
| Deferred | Loops, local mutation and statement interpretation | Six scalar helpers replace the width loop for all u64 values. |
| Deferred | Aggregate arguments/results, struct layouts and constant indexing | Explicit scalar field descriptions preserve the fixed example without an aggregate interpreter. |
| Deferred | Strings and computed string builtin arguments | Neither example computes strings. |
| Deferred | Signed/narrow function signatures and casts inside helpers | Bool/u64 suffice; normal table construction can narrow known widths to u8. |
| Deferred | Generics, overloads, reflection and function values | Fixed schema computations need no specialization or indirect calls. |
| Deferred | New hover/value UI and incremental evaluation cache | Compiler diagnostics and recomputation are sufficient initially. |
| Still excluded | I/O, native memory, FFI, allocation, floats, workers and recursion execution | They add effects or representations unrelated to flag/table derivation. |

## 4. End-to-end Slipstream proof

These are proposed programs and semantic traces, not claimed executions on the
current compiler. They use the same illustrative fields and values as the full
design; they are not a new survey of a Slipstream checkout.

### 4.1 NEED flag: full outcome retained

The build supplies only independent inputs:

```sh
goose++ build --define FACT_BUILD_EDGES=false --define FACT_BUILD_PATHS=true main.goose
```

The proposed source is:

```goose
const fn needs_edges(edges: bool, paths: bool) -> bool {
    return edges || paths;
}
const NEED_EDGES: bool =
    needs_edges(build::FACT_BUILD_EDGES, build::FACT_BUILD_PATHS);

fn main() {
    const if NEED_EDGES { /* edge-fact implementation */ }
    else { /* implementation without edge facts */ }
}
```

The existing CLI lookup supplies false and true. Call binding produces two
bool parameters; `ConstBool` produces true. The checked global initializer
becomes `true`, and the const-if selector keeps the edge-fact body. For inputs
`(false,false)`, `(false,true)`, `(true,false)`, `(true,true)`, the result is
respectively false, true, true, true. No `needs_edges` runtime specialization
exists at O0 or O2.

Delete the script's NEED expression and NEED CLI argument. Change the use from
`build::NEED_EDGES` to `NEED_EDGES` (or its ordinary source namespace). The
FeatureSet aggregate is gone; no behavior was lost. For this particular OR,
an ordinary const expression already suffices without a function. The marker
adds reusable parameterized logic, not a new ability to compute OR.

### 4.2 Width table: fixed example retained, general schema traversal lost

Replace the mutable width loop with a fixed binary decomposition. Helper `wN`
accepts a number fitting N bits; callers maintain that precondition, and
`width64` accepts every u64. Zero has width one, as in the full design.

```goose
const fn w2(n: u64) -> u64 {
    return if n > 1 { 2 } else { 1 };
}
const fn w4(n: u64) -> u64 {
    return if n > 3 { 2 + w2(n >> 2) } else { w2(n) };
}
const fn w8(n: u64) -> u64 {
    return if n > 15 { 4 + w4(n >> 4) } else { w4(n) };
}
const fn w16(n: u64) -> u64 {
    return if n > 255 { 8 + w8(n >> 8) } else { w8(n) };
}
const fn w32(n: u64) -> u64 {
    return if n > 65535 { 16 + w16(n >> 16) } else { w16(n) };
}
const fn width64(n: u64) -> u64 {
    return if n > 4294967295 { 32 + w32(n >> 32) } else { w32(n) };
}

// Scalar layout description: one maximum per field, in wire order.
const MAX_0: u64 = 1;
const MAX_1: u64 = 31;
const MAX_2: u64 = 255;
const WIDTH_0: u64 = width64(MAX_0);
const WIDTH_1: u64 = width64(MAX_1);
const WIDTH_2: u64 = width64(MAX_2);

// Ordinary array construction; no aggregate is interpreted by const fn.
const WIDTHS: u8[3] = [WIDTH_0 as u8, WIDTH_1 as u8, WIDTH_2 as u8];
const RECORD_BYTES: u64 = (WIDTH_0 + WIDTH_1 + WIDTH_2 + 7) / 8;
struct RecordBytes { data: u8[RECORD_BYTES] }
fn first_width() -> u8 { return WIDTHS[0]; }
```

For N=2 the base helper returns the correct width over 0..3. For a 2K-bit
input, if the high K bits are nonzero, its width is K plus their width;
otherwise its width is the low part's width. Induction through K=2,4,8,16,32
proves `width64(n) = max(1, bit_length(n))` for every u64. Each evaluation takes
six calls and a bounded number of expression visits, well under the limits.
No overflowing left shift, float logarithm, loop or recursive execution occurs.

| Third maximum | Computed widths | Sum in bits | Computed bytes |
|---:|---|---:|---:|
| 255 | 1, 5, 8 | 14 | 2 |
| 1023 | 1, 5, 10 | 16 | 2 |
| 2047 | 1, 5, 11 | 17 | 3 |

The scalar initializers normalize to typed literals. Existing integer constant
evaluation computes RECORD_BYTES and its array extent; ordinary casts and
array initialization assemble the byte table. All widths fit u8 (1..64).
Runtime code reads WIDTHS with existing indexing. It may use ordinary global
initialization/storage machinery for the table; the guarantee is **no width
helper execution at startup and no emitted helper bodies**, not a new static
aggregate data-placement guarantee. The computed byte extent agrees with the
full design in all three cases; width64(0)=1 and width64(u64.max)=64.

**The original array-of-FieldSpec input and array-returning function do not
survive.** Adding a field requires adding a scalar width name, a table entry
and a term in the byte sum. No width or byte-count number is maintained by
hand, but field enumeration remains explicit. This loss is acceptable for the
fixed worked schema: it removes the aggregate interpreter and dependency
service while retaining automatic numerical derivation. It is not a substitute
for arbitrary schema traversal. Reconsider aggregates only when real schema
size/churn demonstrates that explicit enumeration is the remaining problem.

## 5. Compiler footprint and acceptance gate

Count physical added/changed compiler lines, including comments, once per
piece; test and documentation lines are separate. Put the new scalar checking
and binding helpers in one `src/typecheck_const_calls.h` header. Do not spread
an interpreter through flow analysis, codegen or runtime files.

| Piece | Proposed touch points | Compiler lines |
|---|---|---:|
| Declaration marker and round-trip spelling | `parser.h`, `ast.h`, `dump.h:682` | 35–55 |
| Signature/body whitelist and bool/u64 kind validation | New helper header; existing function/name maps | 70–105 |
| Scalar argument binding, evaluator call/if dispatch, typed results | New helper header, `typecheck_exprs.h`, `typecheck_expansion.h` | 90–135 |
| Scalar global initializer normalization and source retention | New helper header, `ast.h`, early checker/resolve entrypoint | 45–70 |
| Constant name traversal and scope validation | `typecheck.h`, helper header | 25–40 |
| Active call guard, depth/visit limits and diagnostic notes | Helper header, existing diagnostic API | 35–55 |
| Runtime-call rejection, function-value rejection and exemplar skip | `typecheck_calls.h`, function-value checking path, `typecheck.h` | 25–40 |
| Helper declarations, include wiring and invariant checks | `typecheck.h`, `main.cpp`, checker boundary | 15–20 |
| **Total** | **No new runtime or aggregate codegen** | **340–520** |

These estimates include the small type checker; it is not disguised as free
reuse of ordinary function specialization. They also include source retention
and runtime escape rejection; do not omit those to reach a smaller headline.
Reuse the existing general AST visitors/dump infrastructure with only the new
marker/source field handling. No AST node kind, bytecode, constant arena,
layout scheduler, new language-service transport or runtime library is needed.

Budget roughly 250–400 test lines and 60–100 reference/sample lines in addition:
**650–1,020 total implementation/test/documentation lines**, excluding this
trim document. A planning allowance is **4–6 engineer working days**, mostly
for early-check integration and rejection coverage; the line estimate is the
primary scope budget. Neither count is measured implementation evidence.

Before implementation is accepted:

1. Run the NEED truth table and three width-table configurations at O0/O2;
   inspect generated C for no marked helper prototypes, bodies or calls.
2. Check width64 over all 16-bit inputs, zero/u64.max, and both neighbors of
   every power of two through bit 63 against an independent bit-length oracle.
   Check returned table bytes, record extent and ordinary runtime reads.
3. Exercise existing scalar contexts, early conditional fields and constructors;
   excluded semantic errors stay excluded, and excluded parse errors still fail.
4. Reject wrong kinds, negative u64 inputs, out-of-range literals, extra/missing
   arguments, ordinary-function calls, free body names, layouts, loops, local
   variables, strings, aggregates, aliases, overloads and runtime escapes.
5. Verify both if arms are type checked, only the selected arm incurs value
   faults, and boolean operand behavior agrees with existing ConstBool rules.
6. Test direct/mutual active call cycles, global argument cycles, forward names,
   local shadowing and each limit boundary; failures carry the operation's
   file/line plus the requesting call/global location.
7. Alternate CLI inputs and edit helpers in check/build and LSP snapshots.
   Ensure normalization preserves source and recomputes per configuration.
   Specialized hover/navigation polish is not an acceptance requirement.

If implementation needs an aggregate value type, general dependency graph,
ordinary function specialization during constant evaluation, a retained cache,
or a new emitter, revisit this trim before expanding scope. If its compiler
diff exceeds 520 lines, report which necessary integration assumption failed
and re-estimate; do not silently pull the full design back in.

Validation of this document: inspected the prior design, window trim and cited
source boundaries; checked the width decomposition against an independent
integer oracle on 65,680 inputs (all 16-bit values, u64 power-of-two boundaries
and u64.max), estimate sums, link targets and whitespace. No compiler code
was changed, no Goose build was run, and nothing was pushed.
