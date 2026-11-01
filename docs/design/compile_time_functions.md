# Compile-time functions (v1)

Status: proposed; design only. Source observations below refer to fork master
`f48d26c2cd77b144cbcb782d8525b129a1a2bf96`. No compiler changes are part of this
branch. The structure follows `packed-word.md`. The requested companion
`window_views_v1_trim.md` is absent from this revision.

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
| Integer constants | [`src/typecheck_exprs.h:2633`](../../src/typecheck_exprs.h#L2633) checks fill counts; lines 2653–2781 evaluate integer literals, names, unary/binary operations and extents. Calls and aggregate indexing need new evaluator dispatch. [`src/typecheck_exprs.h:1642`](../../src/typecheck_exprs.h#L1642) delegates integer folding to `FoldIntOp`; reuse numeric semantics rather than host C arithmetic. |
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
Structs and arrays have value semantics: assignment and argument passing copy;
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
