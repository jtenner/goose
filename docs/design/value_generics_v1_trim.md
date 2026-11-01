# Value generics: v1 trim

Status: design only. This recommendation supersedes the implementation scope
and estimate in [value_generics.md](value_generics.md); that document remains
the record of the larger proposal. No compiler build or execution was performed
for this trim. The proofs below are source-level derivations, not test results.

Source baseline: `f48d26c2cd77b144cbcb782d8525b129a1a2bf96`.
The owner reports that the window-view trim reduced a 20–33 day design to
167 compiler lines. Apply that discipline: justify machinery against the actual
examples, rather than reduce the estimate while retaining the architecture.
`git show master:docs/design/window_views_v1_trim.md` fails in this checkout:
local master is the baseline above and does not contain that file. This document
does not claim to have read it; the landed record checker/emitter supplies the
record evidence below.

## 1. Recommendation and cost model

**Ship the usage pattern first, with zero new compiler lines. Defer the
value-parameter language feature.**

The three examples need specialization on a concrete storage or record type.
They do not require a second category of generic argument:

| Larger proposal | Trimmed spelling | Compile-time fact already present |
|---|---|---|
| `Table<u64, const 64>` | `Table<u64[64]>` | Fixed array element type and extent |
| `Ring<u8, const 256>` | `Ring<u8[256]>` | Fixed array extent, available through `slots.len` |
| `read_width<const 4>(at, data)` | `read_value<Wire4>(at, data)` | Concrete record fields determine its byte extent |

These are ordinary user-visible types, not compiler-created dummy arrays,
encoded integer witnesses, preprocessing, generated declarations, or new
syntax sugar. The array is the actual storage. The record is the actual wire
schema. Existing type arguments already carry their identity through checking
and emission.

This is intentionally **not an implementation of general value generics**.
The literal APIs of the larger proposal do not survive. Their useful storage
and reading operations do, as shown in §5. If explicit independent value
parameters are themselves a requirement, this zero-line recommendation does
not satisfy that requirement; it must not be advertised as doing so.

For supported fixed-array instantiations, capacities need no runtime field or
argument. Existing code generation emits a fixed-array `.len` as its numeric
extent, including at O0. That does not mean arbitrary indexing becomes unchecked,
or that every temporary vanishes at O0. Mutable ring head/count and input-slice
lengths remain runtime values. No new allocation, layout, or safety semantics.

## 2. Source evidence for the smaller route

All links and line ranges refer to the baseline above.

| Existing machinery | Evidence read and implication |
|---|---|
| Type-only parameters and arguments | [src/parser.h:535](../../src/parser.h#L535), 535–552, and [src/parser.h:1855](../../src/parser.h#L1855), 1855–1876, already parse the types used here. No mixed-list grammar is needed. |
| Binding the complete storage type | [src/typecheck.h:1056](../../src/typecheck.h#L1056), 1056–1105, substitutes a bare generic type with its bound type. Substituting `Storage = u8[256]` does not evaluate an expression involving a value parameter. |
| Concrete struct fields and cache | [src/typecheck_types.h:148](../../src/typecheck_types.h#L148), 148–172, caches by `TypeArgsEq`, binds arguments, and substitutes field types. A field `slots: Storage` becomes the already-concrete fixed array. |
| Identity already includes extent | [src/typecheck.h:947](../../src/typecheck.h#L947), 947–978, compares nominal arguments and compares fixed arrays by element type and evaluated size. `u8[256]` and `u8[1024]` are distinct without a value key. |
| Existing function specialization | [src/typecheck_calls.h:730](../../src/typecheck_calls.h#L730), 730–738, checks explicit type arguments; 1623–1650 compares parameter types and bindings for reuse. These keys already distinguish the storage/record types here. |
| Constant extents at the use site | [src/typecheck.h:855](../../src/typecheck.h#L855), 855–880, evaluates/caches array sizes. [src/typecheck_exprs.h:2653](../../src/typecheck_exprs.h#L2653), 2653–2696, handles build definitions, literals, and global constants; 2736–2777 handles integer binary expressions. No new evaluator or conversion policy is needed. |
| Existing scope validation | [src/typecheck_calls.h:28](../../src/typecheck_calls.h#L28), 28–32, validates names in explicit type arguments. [src/typecheck_exprs.h:2588](../../src/typecheck_exprs.h#L2588), 2588–2608, rejects local names in constant extent contexts. This trim does not bypass that restriction. |
| Default initialization | [src/typecheck_builtins.h:426](../../src/typecheck_builtins.h#L426), 426–450, substitutes/validates `default<T>()` and constructs fixed structs/arrays. [src/codegen_builtins.h:268](../../src/codegen_builtins.h#L268), 268–284, emits initialization. |
| Literal fixed length | [src/codegen_nodes.h:267](../../src/codegen_nodes.h#L267), 267–292, lowers `.len` via `ArrayView`; [src/codegen_values.h:355](../../src/codegen_values.h#L355), 355–374, sets a fixed array's length to `cat(ArrSize(...))`, not a header load. |
| Layout and C identity | [src/codegen_types.h:336](../../src/codegen_types.h#L336) computes fixed array size as extent times element size; 415–440 compares mangle parts, and 466–491 incorporates type arguments and fixed extents into names. |
| Reader substitution precedes schema checking | [src/typecheck_record_read.h:6](../../src/typecheck_record_read.h#L6), 6–18, calls `Subst` before rejecting generic record declarations. A generic *function* supplying `Wire4` is not a generic *record*. Lines 38–57 derive the extent from integer field widths. |
| Reader runtime contract | [src/codegen_record_read.h:6](../../src/codegen_record_read.h#L6), 6–43, evaluates inputs, zero-initializes the result, and checks the entire extent before accessing bytes; 47–80 decodes the fields. |
| Existing build-only branch selection | [src/typecheck_expansion.h:89](../../src/typecheck_expansion.h#L89), 89–112, recognizes build constants; 113–140 compares integer constants; 251–264 selects/resolves the body. No value-binding integration is necessary for the optional configuration wrapper. |
| Existing recursion guard | [src/typecheck.h:2340](../../src/typecheck.h#L2340) sets the limit to 16. [src/typecheck_calls.h:1738](../../src/typecheck_calls.h#L1738), 1738–1748, and [src/typecheck_types.h:34](../../src/typecheck_types.h#L34), 34–51, enforce function/type chain limits. No new guard is needed. |

## 3. Machinery audit

REUSED means the existing path suffices without an edit. REPLACED means the
proposed mechanism disappears in favor of the smaller route described here.
NEW and unavoidable would mean compiler work remains. **There are no NEW and
unavoidable compiler pieces for this scope.** Source support is in §2.

| Piece in the larger proposal | Classification | Trim decision |
|---|---|---|
| Tagged parameters and tagged arguments | **REPLACED** | Use ordinary type parameters bound to actual fixed-array/record types; no new tags or fake types. |
| Mixed-argument parser and resolver | **REUSED** | Parse/resolve existing type syntax only; remove all proposed value-slot disambiguation. |
| Dump changes | **REUSED** | Display the actual type arguments; there is no value syntax to preserve or reconstruct. |
| LSP changes | **REUSED** | Existing type syntax requires no new tokens, roles, completions, or recovery rules; no claim of new editor features. |
| Lexical constant bindings | **REPLACED** | Use `slots.len` for storage extent and a record type for reader width; retain ordinary globals/build constants at concrete use sites. |
| New constant evaluator and conversions | **REUSED** | Use the existing array-size evaluator and its rules unchanged; no promised new typed arithmetic/cast domain. |
| Per-instance extent-expression substitution | **REPLACED** | Substitute the complete concrete storage type, never a template expression `T[N]` containing a new parameter. |
| Equality propagation | **REUSED** | Array equality already includes extent and element type; nominal wrappers already include type arguments. |
| Cache/rollback propagation | **REUSED** | No new state enters the caches or rollback snapshots; existing type specialization owns all differences. |
| Instance guard | **REUSED** | Leave the existing 16-instance chain limit and diagnostics untouched. |
| Body `const if` integration | **REPLACED** | The generic examples need no value-dependent conditional. Optional configuration selection uses existing `build::` conditions. |
| Constructor conditional integration | **REPLACED** | Use ordinary default initialization; no conditional initializer machinery is needed. |
| Value-aware C names and emission changes | **REUSED** | Existing array/record type names and specialization emission suffice. |
| C emission audit | **REUSED** | Inspect existing fixed-length and record-read lowering as a validation activity, not an excuse to add a parallel value-emission path. |

“Reused” is not an allowance for unestimated refactoring. If later execution
finds a defect in an existing path, record and estimate that concrete defect
separately; do not silently reinstate mixed generic machinery.

## 4. Survives, cut, deferred

### Survives in v1

| Item | Slipstream reason |
|---|---|
| One table definition for several fixed capacities | Removes repeated storage definitions without a stored capacity. |
| One ring definition and operations for several fixed sizes | Keeps array layout and wrap arithmetic tied to the same concrete storage. |
| One reader wrapper for concrete record types | Removes width-named wrapper duplication and runtime width dispatch. |
| Existing constant/global/build expressions in concrete array extents | Configuration can choose capacity without a new argument language. |
| Existing build-conditional reader selection | A configured 4/8-byte reader needs no new constant binding. |
| Existing checked indexing and whole-record validation | Safety is still needed for runtime indices and input lengths. |
| Existing layout, identity, specialization, and recursion rules | These already carry the facts the examples consume. |

### Cut from the implementation plan

| Item | Slipstream reason |
|---|---|
| `const` parameter/argument grammar and mixed-list rules | Passing actual storage/record types supplies the three examples' facts. |
| New tagged value representation and value cache keys | Extents are already part of array type identity. |
| New lexical value environments and substitution | There is no independent N or W to bind. |
| Per-instance cloning/evaluation of dependent extents | The caller supplies a complete fixed-array type. |
| New evaluator semantics, scalar conversions, and value diagnostics | Existing extent checking suffices for the supported capacities. |
| New mangles, dump formatting, and LSP integration | No new syntax or identity reaches those components. |
| New const-if/constructor integration | Storage operations use fixed `.len`; reader specialization uses its concrete type. |
| New cap/warning or changes to the instance guard | Existing finite type specialization is unchanged. |
| Promise of arbitrary independent bool/mask specialization | None of the three worked examples consumes such a parameter. |

### Deferred beyond this v1

| Item | Revisit only for this need |
|---|---|
| Actual integer/bool value parameters | A Slipstream operation needs a compile-time value that cannot reasonably be represented by its real storage/schema type. |
| One N driving several differently shaped fields, such as `T[N]` and `u8[(N+7)/8]` | The single-array examples do not establish this need; supplying multiple explicit field types can otherwise duplicate the size. |
| Generic packed widths and generic/array-containing wire schemas | The original proposal already deferred these; the trim does not solve schema generation. |
| Value-dependent fields, variants, constructor fragments, and constraints | None is necessary to store or process the concrete examples. |
| Values without storage, enum/string/float values, inference/defaults/CTFE | No demonstrated example justifies their separate semantic systems. |
| Specialized power-of-two ring algorithms chosen from generic N | The overflow-safe general wrap operation works for both example sizes. |

There is no new constraint that forces `Storage` to be a positive fixed array.
The supported library contract is **u64 fixed arrays for the table and u8 fixed
arrays for the ring, with positive lengths**. Arbitrary slices/dynamic arrays
are outside the cost claim even if an operation happens to accept them.
Use concrete public aliases/factories for supported configurations if desired;
do not add a compiler constraint system just to police this usage pattern.

## 5. End-to-end examples and proof obligations

The following is existing Goose syntax, not the rejected `const` syntax.
Each subsection supplies definitions and a callable demonstration; the final
`main` can call all three. These are proposed adoption examples, not new source
files or claimed execution results. Generic functions are specialized on the
explicit complete types shown. Source traces establish the route through the
current compiler; future execution should check the assertions before adoption.

### 5.1 Fixed-capacity table: survives with a storage-type argument

Hand-written `Table64 { slots: u64[64] }` and `Table256 { slots: u64[256] }`,
plus matching `get64`/`get256`, become:

```goose
struct Table<Storage> { slots: Storage }
fn table_get<Storage>(t: Table<Storage>&, index: i64) -> u64 {
    return t.slots[index];
}
fn table_demo() {
    var a = default<Table<u64[64]>>();
    var b = default<Table<u64[256]>>();
    a.slots[3] = 42;
    b.slots[3] = 99;
    assert(a.slots.len == 64);
    assert(b.slots.len == 256);
    assert(table_get<u64[64]>(a, 3) == 42);
    assert(table_get<u64[256]>(b, 3) == 99);
}
```

Trace: the parser accepts each array as a type argument; `GetStructInst`
binds Storage to that whole array and substitutes the field. `default` builds
fixed zero-initialized storage. Function specialization substitutes the same
Storage through `Table<Storage>&`. Indexing sees a concrete u64 array and returns
u64. Type equality and C mangling already distinguish 64 from 256; layout uses
extent times element size. There is no extra capacity field or parameter.
The dynamic index check remains unless existing analysis proves it unnecessary.

Only the element type is fixed by this example's `table_get` result, matching
the old hand-written u64 tables. A broader library API is not required to prove
capacity reuse. Passing a storage type instead of separate T/N also makes
`Table<u64[64]>` and `Table<u64[32 * 2]>` share the existing evaluated-size identity.

### 5.2 Ring buffer: survives with the fixed array's length

Hand-written Ring256/Ring1024 and their repeated cursor operations become:

```goose
struct Ring<Storage> { slots: Storage, head: i64, count: i64 }
fn ring_push<Storage>(r: Ring<Storage>&, value: u8) -> bool {
    if r.count == r.slots.len { return false; }
    var tail: i64 = 0;
    if r.count >= r.slots.len - r.head {
        tail = r.count - (r.slots.len - r.head);
    } else {
        tail = r.head + r.count;
    }
    r.slots[tail] = value;
    r.count += 1;
    return true;
}
fn ring_pop<Storage>(r: Ring<Storage>&) -> u8, bool {
    if r.count == 0 { return 0, false; }
    let value = r.slots[r.head];
    r.head += 1;
    if r.head == r.slots.len { r.head = 0; }
    r.count -= 1;
    return value, true;
}
fn ring_demo() {
    var a = default<Ring<u8[256]>>();
    var b = default<Ring<u8[1024]>>();
    assert(ring_push<u8[256]>(a, 7));
    assert(ring_push<u8[1024]>(b, 9));
    let x, xok = ring_pop<u8[256]>(a);
    let y, yok = ring_pop<u8[1024]>(b);
    assert(xok && x == 7);
    assert(yok && y == 9);
    let empty, emptyok = ring_pop<u8[256]>(a);
    assert(!emptyok && empty == 0);
}
```

Initialization establishes head=count=0. Under `0 <= head < N` and
`0 <= count <= N`, push rejects a full ring. Otherwise its subtraction-first
formula equals `(head + count) % N` without an overflowing intermediate and
produces `0 <= tail < N`. Pop rejects empty; otherwise head+1 is at most N,
wraps at N, and count decreases. Both preserve the invariant. Callers must not
mutate the public state arbitrarily, as in the larger proposal.

The type/cache/layout trace is the same as the table. Crucially, the emitter's
fixed-array `.len` path produces 256 or 1024 as a C expression (§2). It does
not load a runtime capacity. There is no need to convert `.len` into a language
compile-time constant usable by `const if`; ordinary arithmetic on a literal
C extent meets this example's requirement. Head/count remain runtime state,
and bounds checking is unchanged. No new proof engine or mask specialization.

### 5.3 Width reader: operation survives; independent W API does not

Keep the same two concrete wire schemas the larger proposal required. Replace
both `read4` and `read8`, and the proposed value-conditional `read_width`, with:

```goose
struct Wire4 { value: u32 }
struct Wire8 { value: u64 }
fn read_value<Record>(at: i64, data: const u8[:]) -> u64, bool {
    let r, ok = read_record_le<Record>(at, data);
    return r.value as u64, ok;
}
fn reader_demo() {
    var bytes: u8[8] = [1, 0, 0, 0, 2, 0, 0, 0];
    let small, smallok = read_value<Wire4>(0, bytes);
    let large, largeok = read_value<Wire8>(0, bytes);
    assert(smallok && small == 1);
    assert(largeok && large == 8589934593);
    let short, shortok = read_value<Wire8>(1, bytes);
    let negative, negativeok = read_value<Wire4>(-1, bytes);
    assert(!shortok && short == 0);
    assert(!negativeok && negative == 0);
}
fn main() {
    table_demo();
    ring_demo();
    reader_demo();
}
```

Trace: specialization binds Record to Wire4/Wire8. `CheckRecordRead` substitutes
that argument *before* schema validation. The resulting declarations have no
generic parameters, so they pass the nongeneric-record restriction; the wrapper's
own generic parameters do not change that. Their single integer field contributes
4 or 8 bytes to the checked extent. The returned record's `.value` is u32/u64;
the explicit conversion gives the wrapper one u64 result contract. The u64
specialization may produce an ordinary redundant-cast warning, not a need for
conditional compilation or a compiler change.

The existing emitter initializes the record to zero, checks the whole extent,
and decodes the selected concrete schema. There is no runtime width selector,
no new branch-elimination pass, and no mismatched width supplied separately
from the schema. For the example bytes, decoding yields 1 or `2 * 2^32 + 1`.
For the two bad offsets the guard prevents reading, leaving value=0 and ok=false.
This establishes the operation through parsing, substitution, schema checking,
layout, emission, and its runtime algorithm, without a new generic concept.

**Loss:** `read_width<const W>` with an independent caller-provided W cannot be
expressed under the trim. An arbitrary numeric width no longer selects a schema
through that API. This is acceptable for these examples because they support
only two already-declared schemas, both addressable directly by type; the larger
proposal did not generate arbitrary-width schemas either.

For the original build-configured use, an optional separate wrapper uses only
existing `const if` (requires `--define RECORD_WIDTH=4` or another explicit value):

```goose
fn read_configured(at: i64, data: const u8[:]) -> u64, bool {
    const if build::RECORD_WIDTH == 4 {
        return read_value<Wire4>(at, data);
    } else {
        const if build::RECORD_WIDTH == 8 {
            return read_value<Wire8>(at, data);
        } else {
            return 0, false;
        }
    }
}
```

This preserves zero/false for unsupported configured widths without input reads,
and only the selected concrete reader for supported widths. Several widths in
one program use explicit type calls; no mutable configuration or hidden dispatch.
The wrapper is ordinary application code, not a compiler special case.

### 5.4 What the proof does and does not establish

| Example | Result under this trim | Lost capability |
|---|---|---|
| Table capacities 64/256 | One storage definition and operation, distinct fixed layouts, no capacity field | Independent N binding and its syntax |
| Ring sizes 256/1024 | One storage definition and push/pop pair, constant extent arithmetic | Generic-N-based algorithm selection/constraints |
| Reader widths 4/8 | One type-specialized decoding wrapper; optional build selection | Independent numeric W API; arbitrary width-to-schema mapping |

A concrete capacity can also be written as
`Ring<u8[build::RING_SIZE]>` or `Table<u64[CAP]>` for an eligible immutable
global CAP. Those are existing constant array extents, subject to existing
scope/range/layout rules; no new generic value-binding semantics are implied.

The original generic example had a convenient independent T parameter; this
trim's illustrated operations deliberately fix the table payload to u64 and
ring payload to u8. Their storage definitions remain type-generic. A request
for a broader library should establish its API separately, not smuggle in a
new value-parameter system under the capacity example.

No runtime measurements or successful compilation of these snippets are claimed.
Before adopting the usage pattern, run the combined examples and the configured
wrapper under the fork, with O0/O2 checks of generated C and boundary tests for
full rings, wraparound, repeated reuse, extreme offsets, and short/unaligned
records. This is a future validation gate, not permission to build in this
document-only task. A failing existing path is a concrete finding to assess,
not evidence that the full 1,300–2,100-line proposal is automatically necessary.

## 6. Trimmed compiler estimate, per piece

The estimate is **0 new or substantively edited compiler lines**. It is not a
167-line target chosen to imitate the other feature: these three examples can
avoid adding a language feature altogether. No compiler implementation phase
is proposed. Source inspection/documentation and future example validation are
work, but they are not compiler line items.

| Piece | New/edited compiler lines | Why |
|---|---:|---|
| Parameter/argument representation, parser, resolver | 0 | Existing type arguments only |
| Dump and LSP handling | 0 | No new syntax or display representation |
| Lexical bindings and constant evaluator | 0 | Type bindings and existing extent constants |
| Per-instance extent substitution | 0 | Substitute a complete concrete array type |
| Equality, caches, cloning, rollback | 0 | No new identity dimension or mutable state |
| Instance guard and diagnostics | 0 | Existing type-instantiation limits/errors |
| Body/constructor const-if integration | 0 | Not required; build-only selection already exists |
| C names, layouts, emission | 0 | Existing fixed arrays and record snapshots |
| Emission audit | 0 | Read/validate existing paths; no new lowering |
| **Total** | **0** | **Usage-pattern v1, not a value-generics implementation** |

Optional later adoption would add ordinary Goose examples/tests, not compiler
machinery. They are not being added by this doc-only change. There is no hidden
source generator, library intrinsic, toolchain patch, new trait, or compiler
constraint in the estimate. If the owner later requires the deferred independent
N/W APIs, provide a separate nonzero design; do not present this estimate as
covering them.

## 7. Decision

The larger design treated new value parameters as the starting point. The trim
starts with the Slipstream operations and uses their existing storage/schema
types as specialization inputs. All three useful operations survive; the new
language API does not. That is the smallest recommendation supported by these
examples and this source audit.

Keep `value_generics.md` as deferred design history. Adopt this trim's scope and
zero-compiler-change estimate for v1; return to the language feature only with
a concrete case that the storage/schema-type route cannot satisfy acceptably.
