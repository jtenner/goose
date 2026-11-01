# Compile-time functions (v1)

Status: proposed; design only. Source observations below refer to fork master
`f48d26c2cd77b144cbcb782d8525b129a1a2bf96`. No compiler changes are part of this
branch. The structure follows `packed-word.md` and the minimal-scope/cost
treatment in `window_views_v1_trim.md`, read from `design/window-views` at
`aeb9be82` because that companion document is absent from this revision.

## 1. Scope and cost model

Add `const fn`: an explicitly marked, pure subset of Goose functions that the
checker can interpret. Calls in constant contexts evaluate implicitly. The
same declaration can be called at runtime; checking or evaluating it does not
by itself make runtime code live. This delivers derived feature flags and
fixed width/size tables without a general compile-time execution environment.

Use a typed interpreter, not generated C, TinyCC, or a subprocess. Values are
compiler-owned scalars and finite aggregates. No program allocation, native
address, I/O, environment access, clock, randomness, or worker execution is
available. Evaluation is independent of optimization level and host byte order.

V1 adds two small bridges: `const build::NAME: T = expression;` publishes a
computed configuration value, and `comptime(expression)` forces evaluation
where the surrounding language otherwise permits runtime evaluation. Both
are proposed syntax, not commands that work on master today.

## 2. Existing compiler: evidence and integration boundaries

Paths and line numbers in this section are pinned to the revision above.
These observations establish integration points, not existing support for calls.

| Area | Current machinery and consequence |
|---|---|
| Declaration parsing | [`src/parser.h:511`](../../src/parser.h#L511) dispatches function declarations separately from `const` variables; [`src/parser.h:1038`](../../src/parser.h#L1038) records `isconst`. Add lookahead for `const fn`; do not reinterpret ordinary variables. |
| Meaning of const | [`src/typecheck_flow.h:2509`](../../src/typecheck_flow.h#L2509) applies a const type qualifier to variable declarations. A forced-evaluation expression avoids changing every existing const initializer into mandatory compile-time execution. |
| Build namespace | [`src/parser.h:372`](../../src/parser.h#L372) rejects declarations in `build`; [`src/ast.h:2967`](../../src/ast.h#L2967) looks up build definitions as AST nodes. Add a dedicated derived-definition declaration and lookup path, not unrestricted namespace declarations. |
| Build uses | [`src/typecheck_nodes.h:85`](../../src/typecheck_nodes.h#L85) clones a build value and assigns the use location. Preserve that location behavior when materializing computed results. |
| Integer constants | [`src/typecheck_exprs.h:2640`](../../src/typecheck_exprs.h#L2640) checks fill counts; lines 2653–2781 evaluate integer literals, names, unary/binary operations and extents. Calls and aggregate indexing need new evaluator dispatch. [`src/typecheck_exprs.h:1642`](../../src/typecheck_exprs.h#L1642) delegates integer folding to `FoldIntOp`; reuse numeric semantics rather than host C arithmetic. |
| Name dependencies | [`src/typecheck.h:909`](../../src/typecheck.h#L909) walks identifiers, unary/binary expressions and selected dot expressions. Extend this to call arguments, indexed aggregates and transitive function dependencies while preserving local shadowing diagnostics. |
| Conditional bodies | [`src/parser.h:1433`](../../src/parser.h#L1433) parses both branches. [`src/typecheck_expansion.h:179`](../../src/typecheck_expansion.h#L179) evaluates the condition; lines 251–267 select and resolve only the chosen body. Evaluation belongs before this selection, not in emission. |
| Conditional fields | [`src/resolve.h:230`](../../src/resolve.h#L230) selects fields before resolving active field types. [`src/typecheck_expansion.h:200`](../../src/typecheck_expansion.h#L200) creates an early checker, selects fields, and rejects type-parameter conditions. Function evaluation needs an early dependency-aware checking entrypoint. |
| Condition operands | [`src/typecheck_expansion.h:86`](../../src/typecheck_expansion.h#L86) validates both boolean operands, including `&&` and `||`. Keep operand eligibility checks even when value evaluation can short-circuit. |
| Constant strings | [`src/typecheck_builtins.h:1152`](../../src/typecheck_builtins.h#L1152) recognizes string literals and aliases. Call results must also feed this adapter. Its users include atomic orders at line 165, embedded file paths at line 1183, and shader arguments at line 1212. |
| Expansion values | [`src/typecheck_expansion.h:271`](../../src/typecheck_expansion.h#L271) materializes constants for structural expansion. Route supported function results through the same typed constant service. |
| Runtime emission | [`src/codegen_frames.h:319`](../../src/codegen_frames.h#L319) collects specializations with `live` and a body. [`src/codegen.h:1541`](../../src/codegen.h#L1541) collects them, then emits prototypes and bodies at lines 1551–1556. Compile-time checking must not set runtime liveness. |

## 3. Syntax and constant contexts

```goose
const fn needs_edges(edges: bool, paths: bool) -> bool {
    return edges || paths;
}
const build::NEED_EDGES: bool =
    needs_edges(build::FACT_BUILD_EDGES, build::FACT_BUILD_PATHS);

fn main() {
    const if build::NEED_EDGES { /* selected fact implementation */ }
    let fixed = comptime(needs_edges(true, false));
    // An ordinary call to needs_edges with runtime arguments is legal too.
}
```

`const fn` is the sole function marker. It promises eligibility, not mandatory
execution at compile time. No separate dual-mode declaration or compile-only
modifier is needed: the call context determines execution, and runtime
reachability determines emission. Ordinary `fn` is never interpreted just
because an optimizer could prove its arguments constant.

V1 permits named, non-generic, top-level functions with explicit parameter and
single result types. No overloading of marked functions in v1: require a unique
qualified function name. This keeps early resolution independent of runtime
specialization. No function values, callbacks, captures, nested marked
functions, extern/export/thread/SIMD modifiers, or implicit reference adaptation.
Ordinary runtime callers can call a marked function directly. Recursion is
rejected in v1, so recursive modifiers are rejected too.

`comptime(expression)` is a compiler intrinsic with one expression argument,
not an ordinary callable function. It returns the expression's typed constant
value and never executes at runtime. It cannot capture a local or parameter
from a runtime caller, even if an optimizer knows that value. Inside an
interpreted function, ordinary local reads and calls already evaluate there;
`comptime` is unnecessary and cannot turn a parameter into a type-level value.

A derived build declaration must appear at top level, spell the explicit
`build::` prefix, have one name, an explicit eligible type, and one initializer.
The compiler registers it in a compilation-wide derived-definition table;
it is not a runtime global. CLI definitions remain input literals. A duplicate
source name or collision with a CLI name is an error, regardless of matching
values; there is no override precedence. Other declarations in `build` remain
illegal. A derived definition can hold an aggregate even though CLI inputs
remain booleans, integers and strings. Qualified reads work across imports.

Evaluate all derived definitions after registration, in dependency order,
including unused ones. Forward references are allowed. Diagnose cycles with
the full chain of definitions and function calls. Reading a derived value
must not require its source declaration to precede its use. Missing CLI inputs
are errors at their source use; v1 adds neither default inputs nor optional lookup.

| Constant context | Accepted result and rule |
|---|---|
| Derived `build::` initializer; `comptime(e)` | Any eligible scalar or aggregate, with explicit type fitting at the destination. |
| `const if` in bodies, field lists and constructor lists | Bool only; calls may compute the condition. Keep type-dependent field conditions forbidden. |
| Fixed array size, limited capacity, array fill count | Integer with existing nonnegative/range constraints. Calls and constant table element reads are supported. |
| Integer match patterns | Integer; retain existing fitting, duplicate and exhaustiveness checks. |
| `const for` constant sources | Existing supported source kinds accept computed values. Do not add aggregate iteration to structural expansion; ordinary loops handle arrays inside functions. |
| Compile-time string builtin arguments | Computed immutable strings, subject to each builtin's existing validation; this includes atomic orders and embed path/source arguments. |
| Ordinary variable/field/default initializers | No new implicit execution requirement. Use `comptime(e)` to force it, or a derived build value. |

There is no call syntax in `--define`, no macro substitution into import paths,
no type-valued results, no new constant generic arguments, and no compile-time
execution of arbitrary default expressions. Runtime function parameters remain
invalid in signature extents and `const if`, even for a marked function. Use
ordinary `if` inside the function to branch on its arguments.

## 4. Evaluable values and operations

Support bool and fixed-width i8/i16/i32/i64/u8/u16/u32/u64, fixed arrays of
eligible values, and fixed non-generic structs whose active fields are eligible.
Require ordinary non-root structs without pads or field defaults in v1;
construct every field explicitly. Structs and arrays have value semantics: assignment and argument passing copy;
local field/element writes never mutate inputs or another frame. Explicit
constructors and fixed fill literals are supported. All elements must be
initialized before a read. Result and local types cannot depend on arguments.

Strings are immutable byte sequences, exposed as `const u8[:]` with compiler
storage ownership, not general slices. Permit literal/build strings, assignment,
argument/result passing, `.len`, checked byte indexing, and equality/inequality.
No concatenation, formatting, substring slices or Unicode services in v1.
This is enough to select existing strings for constant string consumers.
A string within a returned struct owns its bytes through the constant arena;
it cannot retain a pointer into an interpreter frame.

Permit typed integer arithmetic, bitwise operators, comparisons, boolean
operators, explicit integer casts, array indexing and `.len`, struct field
reads/writes, local `let`/`var`/`const`, assignment and compound assignment,
blocks, `if`/`else`, integer range/count `for`, `while`, `break`, `continue`,
and `return`. Direct calls must target eligible `const fn` declarations.
Global reads are limited to build values and immutable globals whose entire
initializers pass this same evaluator. Record transitive constant dependencies;
never read the runtime global store.

Use Goose's typed numeric rules, including width, signedness, division/remainder,
shifts and conversion rules, through shared semantic helpers. Reject division
by zero, invalid checked conversions, invalid indexing and arithmetic operations
that the constant rules reject. Never use C undefined behavior or silently
substitute a result when folding fails. Differential tests against the existing
integer constant evaluator are a release gate, especially u64 high bits, negative
remainder, shift boundaries and signed overflow. Successful dual-mode evaluation
must agree with runtime execution for the same valid inputs.

Exclude floating point (cross-host reproducibility), varints and index types
(extra representation rules), enums and packed words (unneeded interpreter
representations), growing/limited arrays, general slices, references, pointers,
relative references, allocation, destructors/defer, exceptions/nonlocal return,
match, reflection and structural `const for` inside marked bodies. Also exclude
native memory, atomics, workers, FFI, I/O, shader compilation and `embed_file`
execution inside them. Each adds effects or machinery unnecessary for the two
Slipstream tasks. A computed path may be passed to an existing embed builtin
outside the interpreter; that builtin still has its own external dependencies.

Eligibility is checked over the selected function body, including both ordinary
`if` branches, before interpretation. A forbidden call in `if false` is still
an eligibility error. Excluded `const if` bodies remain unchecked. This provides
one honest pure-function contract rather than a function that works at compile
time only for particular paths. Value faults such as indexing are diagnosed
only if execution reaches them, subject to existing static checker diagnostics.

## 5. Determinism and termination

The same sources, explicit build inputs, compiler semantic version and target
configuration produce the same constant values. No host ABI layout queries are
supported. Struct constants are logical fields, never host memory images.
Evaluation order is source order and string comparison uses bytes, not locale.

Reject cycles in the selected marked-function call graph, including mutual
recursion, with a call-chain diagnostic. Loops provide the required table
construction; recursion adds no Slipstream value in v1. Acyclic calls still
have a depth limit of 128 interpreter frames to protect compiler resources.

Each top-level constant request receives 1,000,000 steps and a 16 MiB logical
value-storage limit. One step means one typed expression/statement dispatch;
charge each loop backedge and each scalar/byte copied or compared in aggregates
as well. Charge storage before allocating a value, including temporary copies,
with checked size arithmetic. Storage accounting includes container entries
(at least 16 bytes per slot) as well as payload bytes, so empty structs and huge
arrays cannot evade it. Release temporary accounting when frames/values die.

Nested calls and dependent definitions share the root budget; they cannot reset
it. Completed cached results carry logical evaluation cost and peak-storage
metadata and are charged as if evaluated uncached. Thus cache warmth cannot
change whether a request passes. Use no persistent result cache in v1; scope
caches to one compilation/configuration, and invalidate on LSP input changes.

Budget exhaustion is a hard source-located compile error, never runtime
fallback, a partial value, or a compiler hang. Limits are fixed in v1; no
unlimited switch. Evaluation itself is bounded; this is not a proof that every
user loop terminates. The diagnostic identifies steps, storage or depth and
suggests simplifying/splitting the computation. Ordinary compiler input-size
limits still apply outside interpreter requests.

## 6. Compiler integration and runtime code

Parse declarations and both conditional branches without running code. Register
all function signatures, globals and build inputs/derived definitions first.
Introduce a constant-checking service available to both early layout resolution
and ordinary checking. It owns typed constant values, dependency state, budgets
and the interpreter; it must not recursively start the whole compiler pipeline.

Each dependency has unseen/checking/ready/failed state. Resolving an early
condition requests its functions, their signature types, selected bodies and
constant globals on demand. A needed struct layout is itself a dependency.
For example, a field condition calling a function whose parameter needs that
same struct layout is a cycle, with a layout-to-function-to-condition trace.
Do not treat an unfinished layout as an empty struct. This explicit dependency
boundary is the main implementation risk, not the arithmetic interpreter.

Type-check a marked function against its declared types without specializing
on argument values. Select its own `const if` branches using only configuration
and ordinary constant expressions. Check both branches of ordinary `if`; then
verify the supported-node/type whitelist and interpret the checked body using
fresh local frames. No source AST mutation with caller-specific bindings.
Eagerly validate active marked declarations, including unused declarations;
declarations inside excluded `const if` branches retain the existing exemption.

Extend constant-context name traversal to all new expression forms. Preserve
shadowing checks at the request site and collect reads through called functions.
A function's free global names resolve at its declaration site. A caller-local
binding must not leak into the callee or be mistaken for a same-named global.
Keep the ban on type-parameter-dependent field conditions transitively: a call
must not hide a dependency that direct syntax would reject.

After obtaining a condition, select exactly one body/field/constructor branch
and check/emit only it. Both branches must still parse. No inactive semantic
error, function call, allocation, field or default enters the selected tree.
This rule holds at O0. The feature does not change `defer` grammar; defer is
outside the evaluable subset.

Maintain separate constant-checking and runtime-checking records. Evaluator
calls do not set `FnSpec::live`, register runtime call edges, or allocate runtime
frames. Replace completed constant requests with typed scalar or aggregate
constant nodes before runtime liveness analysis. Derived build declarations
have no runtime initialization actions. Aggregate results used by runtime code
may emit data or literal construction, but never the evaluator function call.
Strings materialize as static immutable bytes with ordinary runtime lifetime.

A `const fn` body receives runtime code only when a retained runtime call reaches
it from an ordinary program root; that also applies to its callees. A definition
used only in constants produces neither C prototype nor C function body.
An ordinary call remains a runtime edge even with literal arguments; later
optimization may eliminate it, but correctness never depends on that. V1 bans
exporting or taking a marked function's address, avoiding additional runtime
roots. A wrapper ordinary function can expose it when needed.

Put an assertion at the codegen boundary that no unresolved `comptime` request
or derived-definition initializer remains. Inspect generated C, not just the
native optimizer's dead-code removal, to prove the no-emission guarantee.

## 7. Diagnostics

Use the original operation as the primary file/line location, with notes at
each call site and the constant context that required execution. For example:

```text
layout.goose:14: error: call to ordinary function 'read_config' is not allowed in const fn
layout.goose:10: note: checking const fn 'make_widths'
build.goose:8: note: called here while evaluating build::WIDTHS
build.goose:8: note: a derived build initializer must be evaluable at compile time
```

Eligibility errors are raised before execution, so a forbidden call cannot be
hidden behind a runtime condition. At runtime-call-only uses, an invalid marked
body still produces the first two diagnostics, without inventing an evaluation
stack. Value errors include the operation and useful values: index and extent,
divisor, conversion source/target or exhausted budget and limit. Cycles list
all edges, including layout dependencies. Cap printed call traces at 16 frames,
showing root and innermost frames plus the number omitted.

Preserve source spans through checking and constant materialization; never
report an internal cloned node or line zero as the primary location. For CLI
inputs, note the definition name and value at the source use. LSP diagnostics
must use the same service and limits as check/build/run. Cancellation is an
editor cancellation, not a cached failed constant or permission to emit runtime
fallback. Do not publish partial values after a diagnostic.

## 8. Worked Slipstream examples

These are representative migrations of the pain points in the brief, not
claims about exact identifiers or files in a separately inspected Slipstream
checkout. All after examples use proposed syntax. Widths below count bits
needed to represent a field's maximum value, with a minimum of one bit.

### 8.1 Derive a NEED flag

Before, a build script repeats the relationship between fact families and
shared storage and passes another definition:

```python
need_edges = fact_build_edges or fact_build_paths
args += [f"--define=FACT_BUILD_EDGES={str(fact_build_edges).lower()}",
         f"--define=FACT_BUILD_PATHS={str(fact_build_paths).lower()}",
         f"--define=NEED_EDGES={str(need_edges).lower()}"]
```

After, the script supplies only the two independent FACT inputs:

```goose
struct FeatureSet { edges: bool, paths: bool }

const fn needs_edges(features: FeatureSet) -> bool {
    return features.edges || features.paths;
}
const build::NEED_EDGES: bool = needs_edges(FeatureSet {
    edges: build::FACT_BUILD_EDGES,
    paths: build::FACT_BUILD_PATHS,
});

fn build_facts() {
    const if build::NEED_EDGES { /* allocate/populate edge facts */ }
}
```

For `(edges, paths)` equal to `(false,false)`, `(false,true)`, `(true,false)`,
`(true,true)`, NEED is respectively false, true, true, true. Keep the feature
relation in one function; add other derived NEED values using the same feature
struct. There is no build-script-to-source synchronization for those relations.

### 8.2 Compute a width table

Before, editing the layout requires manually maintaining the matching table
and size alongside it, or generating these literals with a separate script:

```goose
struct FieldSpec { max_value: u64 }
const LAYOUT: FieldSpec[3] = [
    FieldSpec { max_value: 1 },
    FieldSpec { max_value: 31 },
    FieldSpec { max_value: 255 },
];
const WIDTHS: u8[3] = [1, 5, 8];
const RECORD_BYTES: i64 = 2;
```

After, the layout alone supplies the numbers:

```goose
struct FieldSpec { max_value: u64 }

const fn bit_width(max_value: u64) -> u8 {
    var rest: u64 = max_value;
    var width: u8 = 0;
    while rest != 0 {
        width += 1;
        rest = rest >> 1;
    }
    return if width == 0 { 1 } else { width };
}

const fn widths(layout: FieldSpec[3]) -> u8[3] {
    var result: u8[3] = [0, 0, 0];
    for i in 0..3 { result[i] = bit_width(layout[i].max_value); }
    return result;
}

const fn record_bytes(table: u8[3]) -> i64 {
    var bits: i64 = 0;
    for i in 0..3 { bits += table[i] as i64; }
    return (bits + 7) / 8;
}

const build::LAYOUT: FieldSpec[3] = [
    FieldSpec { max_value: 1 },
    FieldSpec { max_value: 31 },
    FieldSpec { max_value: 255 },
];
const build::WIDTHS: u8[3] = widths(build::LAYOUT);
const build::RECORD_BYTES: i64 = record_bytes(build::WIDTHS);

struct RecordBytes { data: u8[build::RECORD_BYTES] }
fn first_width() -> u8 { return build::WIDTHS[0]; }
```

The computed table is `[1, 5, 8]`, its total is 14 bits, and the byte count is 2.
Changing the third maximum to 1023 gives `[1, 5, 10]` and still 2 bytes;
changing it to 2047 gives `[1, 5, 11]` and 3 bytes. `bit_width(0)` is 1 and
`bit_width(u64.max)` is 64, so no logarithm or overflowing left shift is needed.
Fixed length three is deliberate: v1 needs no value generics or dynamic arrays.
A larger schema uses a fixed declared schema length shared by signatures and
loops through ordinary constants; schema-length edits remain source edits.

### 8.3 What this removes

For these migrations, delete the Python/shell NEED derivation expressions,
derived NEED CLI arguments, manually updated width/size literals, and any
script that exists solely to emit those tables. Retain CLI parsing of independent
FACT inputs, schema descriptions, configuration tests, and actual build steps.
Do not promise deletion of scripts that also read external schemas or generate
unrelated code. Retain layout/FFI/persistence compatibility checks: computing a
table correctly does not make different feature configurations ABI-compatible.

## 9. Implementation phases, estimates and acceptance

| Phase | Compiler work | Estimated handwritten compiler lines |
|---|---|---:|
| 1 | Parse/AST markers, derived declarations, intrinsic, source locations and dumps | 200–350 |
| 2 | Typed constant values, eligibility checker, bounded interpreter and numeric adapters | 700–1,100 |
| 3 | Early checking, dependency/cycle service, constant-context adapters and invalidation | 450–750 |
| 4 | Runtime liveness separation, value materialization and diagnostics | 250–450 |

Total: **1,600–2,650 compiler lines**, plus roughly 700–1,100 test lines and
reference/sample updates. Estimate **10–15 engineer working days** for one
engineer familiar with the checker: 1–2 for syntax, 3–4 for evaluation, 3–5 for
early-check integration, and 3–4 for tests and documentation. These are design
estimates, not measured implementation results. Early layout dependencies and
aggregate materialization dominate uncertainty. Generic functions, recursion,
heap interpretation and a compile-time standard library are not in this cost.

Acceptance tests must cover:

1. Scalar arithmetic parity, all integer widths, zero/max values, casts, shifts,
   division/remainder and overflow; byte-string identity independent of locale.
2. Feature truth table and the exact three width-table configurations above;
   arrays/structs copied and locally mutated without aliasing caller data.
3. Every constant context in §3, including table indexing in extents, computed
   strings in atomic-order validation, and computed strings passed to embed
   builtins outside the interpreter. Preserve consumers' existing diagnostics.
4. Both conditional branches parse; inactive semantic errors are ignored in
   bodies, field lists and constructors. Active ones fail at O0 and O2.
5. A parameter works in ordinary `if` but fails as a `const if` condition or
   signature extent. Hidden generic dependencies, local shadowing and illegal
   globals fail; independent forward references succeed.
6. Self/mutual recursion, initializer/layout cycles, infinite loops, excessive
   acyclic depth and oversized aggregates fail with bounded diagnostics. Test
   limit boundaries and identical acceptance with cold/warm caches.
7. Forbidden effects and ordinary calls fail even in ordinary `if false`;
   excluded `const if` bodies remain exempt. An unexecuted valid branch does
   not produce interpreter value faults.
8. Inspect generated C at O0/O2: constant-only helpers and their callees have
   no prototypes/bodies or runtime init calls. A runtime caller makes the
   needed helper live; unused siblings remain absent. Returned table/string
   data may exist, and runtime execution matches interpreted values.
9. Alternate build definitions in fresh compilers and one LSP session; edit a
   helper/global/layout dependency and verify recomputation, correct file/line
   traces, cancellation recovery and no stale selected fields.

Implement tests when implementing the feature; this design branch does not
claim these proposed programs compile on today's compiler.

## 10. Decisions for implementation

The three hardest choices are:

* **One marker, context-driven execution.** Use `const fn` for both phases,
  implicit calls in required constant contexts, and `comptime(e)` elsewhere.
  This preserves existing const-variable meaning without two function dialects.
* **Computed build values with explicit ownership.** Permit only the dedicated
  `const build::NAME` form, reject CLI collisions, and resolve a dependency graph
  during checking. This gives Slipstream derived flags without override order
  or build-script round trips.
* **Small typed interpreter, separate runtime liveness.** Support fixed value
  aggregates and bounded loops, reject recursion/effects, and keep evaluation
  records out of runtime specializations. This provides tables and guarantees
  no helper emission even without optimization.

Deferred: generic marked functions/value generics (not needed for a fixed
schema), recursion (loops suffice), dynamic containers and references (aliasing
and lifetime complexity), floats (determinism), enums/packed words/reflection
(extra representations), string construction (no demonstrated need), function
values/exports (extra roots), and configurable budgets (avoid unbounded builds).
No external specification lookup or owner decision is required to implement
this recommended v1. **Owner questions: none.**

Design validation: read both precedents and the compiler sources cited in §2;
checked citation targets, example arithmetic, branch ancestry and whitespace.
Only this document differs from the base. No compiler implementation or runtime
validation was performed, and nothing was pushed or published.
