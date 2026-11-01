# Value parameters for generics (v1)

Status: design only. No compiler implementation is included.
Source observations refer to fork master
`f48d26c2cd77b144cbcb782d8525b129a1a2bf96`; all source line references below
are to that revision. Proposed syntax is not accepted by that compiler.

This follows the scope, evidence, syntax, diagnostics, implementation, and
test structure of [packed-word.md](packed-word.md). The brief's second
precedent, `docs/design/window_views_v1_trim.md`, is absent from this revision.
The landed record checker is used as evidence for its integration boundary.

## 1. Scope and cost model

Allow ordinary generic structs, enums, and functions to take `i64`, `u64`,
and `bool` constants alongside type parameters. Specialize fixed array
sizes, capacities, and function bodies. This removes hand-written families
such as Table64/Table256 and Ring256/Ring1024 without carrying the capacity
in every object or passing it on every call.

Values are part of compile-time identity, never hidden runtime fields or
arguments. Different capacities may increase generated code and static
storage. Constant bounds enable optimization; they do not prove a runtime
index safe or remove required input checks. No general compile-time function
execution, dependent types, or new allocation mechanism is proposed.

## 2. Existing compiler: evidence and integration boundaries

These are observations from source read for this design, not proposed behavior.
Paths are relative to the repository root; links identify the first line of
the cited interval.

| Area | Evidence and implication |
|---|---|
| Generic declarations | [src/ast.h:402](../../src/ast.h#L402), 402–406, stores a name and optional type bound. [src/parser.h:535](../../src/parser.h#L535), 535–565, parses identifiers and optional type bounds and marks references as `TY_GENERIC`. There is no value-parameter kind. |
| Explicit arguments | [src/ast.h:1125](../../src/ast.h#L1125) stores `vector<TypeExpr *> tyargs`; [src/parser.h:1855](../../src/parser.h#L1855), 1855–1883, tentatively parses each call argument with `ParseType`. Mixed arguments need an AST/parser change. |
| Struct/enum instances | [src/ast.h:1908](../../src/ast.h#L1908), 1908–1945, stores type argument vectors. [src/typecheck_types.h:24](../../src/typecheck_types.h#L24), 24–32, binds those arguments by name; 148–172 caches struct instances by `TypeArgsEq` and substitutes their fields. Values cannot presently distinguish instances. |
| Function specialization | [src/typecheck_calls.h:730](../../src/typecheck_calls.h#L730), 730–738, substitutes explicit type arguments into bindings; 1623–1650 compares parameter types, bindings, literals, and function values when reusing a specialization. Value bindings must supplement this key, not replace its other dimensions. |
| Recursion guard | [src/typecheck.h:2340](../../src/typecheck.h#L2340) sets `MAXNESTEDSPECS` to 16. [src/typecheck_calls.h:1738](../../src/typecheck_calls.h#L1738), 1738–1748, limits in-progress specializations per function. [src/typecheck_types.h:34](../../src/typecheck_types.h#L34), 34–51, applies the analogous declaration-chain guard to types. |
| Array extents | [src/typecheck.h:836](../../src/typecheck.h#L836), 836–880, evaluates integer constants and caches an array size in its shared detail. A value-dependent size must be substituted into instance-owned detail before this cache is filled. |
| Constant name scope | [src/typecheck_exprs.h:2577](../../src/typecheck_exprs.h#L2577), 2577–2608, rejects local variables and other nonconstant names in constant contexts. Value parameters need a distinct lexical binding; looking up a same-named global would be wrong. |
| Conditional selection | [src/typecheck_expansion.h:86](../../src/typecheck_expansion.h#L86), 86–112, evaluates booleans including build definitions and global constants. Lines 200–249 select and flatten conditional fields on declarations and reject generic parameter names in field conditions. Per-instance field selection is not already available. |
| Build values | [src/build_definitions.h:6](../../src/build_definitions.h#L6), 6–50, admits booleans, strings, and integers in `[-2^63, 2^64-1]`, fixes integers to i64/u64, and rejects duplicate definitions. This is configuration input, not a general expression interpreter. |
| Packed words | [src/typecheck_types.h:67](../../src/typecheck_types.h#L67), 67–109, rejects generic words and derives widths from narrow unsigned descriptors, bool, and payload-free enums. A value argument does not create a new `uN` descriptor. |
| Record snapshots | [src/typecheck_record_read.h:6](../../src/typecheck_record_read.h#L6), 6–57, rejects generic structs, conditional fields, padding, defaults, and non-integer fields. It sums fixed integer widths with an object-size limit. Lines 60–77 check the offset/slice and produce a fresh value plus bool. |
| C identities | [src/codegen_types.h:399](../../src/codegen_types.h#L399), 399–475, collision-checks mangles and includes nominal declarations and type arguments. [src/codegen_frames.h:319](../../src/codegen_frames.h#L319), 319–330, names live function specializations with an id suffix when needed. Extend type names; retain this function naming policy. |

**Verification conclusion:** explicit generic parameters and arguments are
type-only. Existing literal-sensitive function specialization is not a way
to supply an integer as a nominal type's generic argument.

## 3. Syntax and value domain

### 3.1 Declarations and use sites

```goose
struct Table<T, const N: i64> { slots: T[N] }
struct Ring<T, const N: i64> { slots: T[N], head: i64, count: i64 }
struct OptionBits<const MASK: u64, const CHECKED: bool> { bits: u64 }
fn capacity<T, const N: i64>(t: Table<T, const N>&) -> i64 { return N; }

// Proposed uses:
type SmallTable = Table<u64, const 64>;
type ConfiguredRing = Ring<u8, const build::RING_SIZE>;
type Doubled = Table<u64, const (32 * 2)>;
```

Require `const` on both the declaration and each value argument. It makes
mixed lists legible and avoids guessing whether an identifier names a type
or a value. The existing `const T` type qualifier remains a type argument:
parse the operand after `const` as a type-or-expression candidate, preserve
its syntax, and resolve its kind against the corresponding parameter. An
identifier is deliberately unresolved at this point. For example,
`Wrap<const i64>` stays a qualified type, whereas `Bits<const true>` supplies
a value. A known type keyword in a value slot gets a kind diagnostic.

After the marker, allow a literal, qualified constant name, or parenthesized
expression. Require parentheses for compound expressions, including unary
minus (`const (-1)`), shifts, and comparisons. This keeps `>` and `>>` inside
expressions separate from generic closing angles. Preserve tentative parsing
and rollback for expressions such as `a < b`; do not make `<` unconditionally
start a generic list.

Allow type and value parameters in any order, with unique names in one
parameter namespace. Type bounds keep their existing meaning. Value types
must resolve to precisely i64, u64, or bool (aliases to them are acceptable),
and cannot depend on a type parameter. No defaults or named arguments.

For a declaration with value parameters, require the complete explicit
mixed argument list on a direct instantiation/call. No inference of values,
array lengths, or arithmetic equations in v1. This also avoids inventing
placeholder syntax for skipped type positions. A type-only generic function
can still infer a whole concrete `Table<u64, const 64>` as its T. Existing
type-only declarations retain their current calling and inference rules.

Inside a generic, a value parameter is an immutable constant of its declared
type. It can be used in ordinary value expressions, fixed array extents,
limited array capacities, and other value arguments. It has no address;
assignment, reference binding, and taking its address fail. Nested functions
inherit the binding by declaration identity, not by an unqualified name map.

### 3.2 Domain and identity

Use only **i64, u64, bool**. These cover sizes, masks, and flags without
adding scalar types or enum/string identity rules. Smaller integer parameter
types add no capacity use case; enforce narrow limits at their actual use.

An integer argument from another integer type is admitted exactly when its
mathematical value fits the declared parameter type; never wrap, truncate,
or reinterpret its bits. Bool accepts only bool. Thus a positive i64 build
constant can supply a u64 parameter, while a negative one cannot.

Represent each checked argument as a tagged value: bool with 0/1 payload,
i64 with canonical 64-bit signed bits, or u64 with canonical unsigned bits.
Do comparisons/conversions with explicit signedness; avoid host signed
overflow. Preserve the source expression separately for diagnostics.

Nominal identity is the declaration identity plus its ordered list of
canonical type/value arguments, with existing qualifiers and enum modes
preserved. For the same `Table<T, const N: i64>`, literal 64, `32 * 2`, a
constant 64, and `build::CAP` equal to 64 all select the same instance.
The source expression, constant's name, source integer width, and configuration
variable's name are not identity. `Table<u64, const 32>` differs from
`Table<u64, const 64>` even if a future body does not use N. Identical fields
do not make distinct nominal declarations equal. Alias expansion retains
the underlying identity.

## 4. Checking and constant expressions

Check the parameter kind and declared scalar type when registering a generic.
At a use site, resolve argument names in the caller's lexical scope, check
arity/kinds, evaluate each value, range-check and normalize it, and only then
look up or create an instance. In a generic body, defer expressions involving
its value parameters until the enclosing instance supplies them. A nested
callee's argument expression uses the caller's bindings, never the callee's
new bindings. Failed normalization must publish no reusable instance.

Allow literals, immutable global constants with eligible initializers,
`build::` values, and enclosing value parameters. Allow parentheses, integer
`+ - * / %`, unary `+ -`, bitwise `& | ^ ~`, shifts, comparisons, and boolean
`! && ||`. No calls, runtime parameters, local variables (including local
`let`), strings, floats, enum values, references, array elements, or arbitrary
field/property evaluation. Global initializer cycles fail with their chain.
Any later write invalidating a relied-on global constant must be rejected.

Untyped integer literals take the expected integer type; otherwise require
matching integer operand types after lossless contextual conversion of
literals. Mixed signed/unsigned typed arithmetic needs an explicit conversion;
allow checked `as i64`/`as u64` in this evaluator, with no wrapping conversion.
Intermediate arithmetic must fit its expression type. Reject overflow,
division/remainder by zero, signed minimum divided by -1, and shift counts
outside 0..63. Left shift must fit; signed right shift is arithmetic.
Bitwise operations use the type's 64-bit representation. Validate both
operands of boolean operations even when the left determines the result.
These are proposed restricted-evaluator rules, not a claim about every
existing constant-evaluation path.

After substitution, validate array extents and layout sizes with checked
arithmetic and the ordinary target limits. An integer fitting i64/u64 does
not imply it is a legal object size. Clone/substitute dependent type details
and their size expressions per instance; never mutate the template's cached
array size. Values used solely in a function body must still distinguish its
specialization key.

## 5. Specialization, C generation, and interactions

### 5.1 Monomorphization and limits

Add a tagged generic argument representation and a value-binding environment.
Thread it through substitution, cloning, equality, overload candidate checking,
instance caches, rollback, diagnostics, dumps, and editor recovery. Do not
encode constants as fake `TypeExpr` nodes. Keep existing type-only paths
compatible, including function specialization's non-generic context keys (§2).

For type C names append a kind-delimited canonical component, for example
`Table_u64_vi64_p64`, `Mask_vu64_18446744073709551615`, or `Flag_vb1`.
Use `n` followed by unsigned magnitude for negative i64 values; do not negate
INT64_MIN in a signed host integer. The examples specify component encoding,
not a new ABI guarantee for complete compiler-generated names. Update raw
mangling and its equality/collision owner check together; distinct values
must never share a C declaration accidentally. Preserve the current unique
function specialization naming policy (§2); dumps should show the mixed
source arguments even when the C function only has an id suffix.

Substitute values before checking the specialized body, selecting `const if`,
and emitting C. Emit constants and concrete extents, not a dictionary,
dispatcher, hidden parameter, or runtime comparison of generic values.
Ordinary runtime `if` remains ordinary; users request compile-time exclusion
with `const if`. Reachable code may retain bounds checks required for safety.

**Keep the existing 16-in-progress-per-declaration guard; add no total cap
or warning in v1.** A growing recursive chain must fail predictably, but a
large finite set of tables is not evidence of a mistake. Apply the same
guard to value-specialized functions, structs, and enums after cache lookup;
recursion to the same instance remains reusable. Report the argument chain
including values. This deliberately also rejects terminating recursions
requiring more than 16 simultaneous instances of one declaration. Do not
silently raise the existing limit. Wide finite expansion remains a compile
time/code-size risk; measure it before designing warning thresholds.

### 5.2 `const if` and configuration

Allow value parameters in **function-body** conditions and constructor
initializer conditions after substitution. Both branches must parse; only
the selected body/initializer fragment is checked and emitted, including
at O0. Extend constant name validation to recognize lexical value bindings.
A constructor must still initialize the target's actual fields exactly once.

Keep **field-list** conditions configuration-dependent only in v1. Reject
conditions naming any generic parameter, including a value parameter.
Changing the number/order of fields per instance would require moving the
current declaration-wide flattening and auditing all field-index consumers
(§2); fixed array fields already deliver capacity specialization. Bool values
still select algorithms, checks, and initializers without changing field lists.

Accept `build::CAP` or `build::CHECKED` as value arguments when their actual
value has the allowed kind and fits. Reject a string build value. Equal
normalized inputs share instances within a compilation; different configuration
values select different instances. A configuration can also affect a body
without appearing in its argument list, so any cross-compilation artifact
cache must include the whole relevant build configuration. Type equality
alone is not a persistent ABI or layout fingerprint. Compare concrete layout
fingerprints when crossing configuration, FFI, or persistent-data boundaries.

### 5.3 Packed words and window record extents

Do not add generic packed-word declarations or an `u<N>` field descriptor in
this change. The current width rules and generic rejection are explicit
(§2). A wrapper can specialize storage for an array of an existing word type,
or a function can select among concrete word formats with `const if`.
This does **not** remove duplication between different packed-word schemas;
that is a separately scoped follow-up needing per-instance word metadata.

Do not relax `read_record_le`'s schema restrictions in this change. A generic
function can call it with a concrete permitted record after substitution,
but a generic record type itself still fails its current check (§2). A width
parameter can select one of several concrete schemas, as in §6.3. The record
extent remains derived from the selected record, never supplied independently
by W: there can be no disagreement between a caller's width and the bytes
that the builtin checks. Arbitrary byte-array records and generic wire fields
need a separate record-reader extension; this proposal makes no claim to
implement them or to eliminate their current restrictions.

### 5.4 Ordinary generics

Preserve nominal identity, type-only inference, reference/ownership rules,
existing enum modes, overload selection, and existing generic restrictions.
For mixed declarations, argument kind and arity filter overload candidates
before body specialization; a rejected candidate is a diagnostic reason, not
a mutation of a shared template. No overload ranking based on particular
constant values, specialization declarations, or value constraints.

Enums may carry fixed arrays depending on a value parameter; value-dependent
variant lists/tags are excluded. A type alias can name a concrete mixed
instantiation, with no additional alias metaprogramming. A specialized function
value has its ordinary runtime signature: constants distinguish its code,
not its runtime arguments. No new permission to make extern/export/thread
entry declarations generic is implied.

## 6. Worked examples

These examples use proposed syntax; they are design examples, not claimed
passing tests on master. Table and ring capacities below are positive and
must also satisfy ordinary layout limits. No constraint-language syntax is
being introduced. Invalid extents fail layout checking; a library needing
stricter semantic invariants can check them in its public operations.

### 6.1 Fixed-capacity table

A small direct-index table currently needs repeated definitions and readers:

```goose
struct Table64 { slots: u64[64] }
struct Table256 { slots: u64[256] }
fn get64(t: Table64&, index: i64) -> u64 { return t.slots[index]; }
fn get256(t: Table256&, index: i64) -> u64 { return t.slots[index]; }
```

Replace them with one element/capacity family (the `Table` definition from §3):

```goose
fn get<T, const N: i64>(t: Table<T, const N>&, index: i64) -> T {
    return t.slots[index];
}
fn table_example() {
    var small = default<Table<u64, const 64>>();
    var large = default<Table<u64, const 256>>();
    small.slots[3] = 42;
    large.slots[3] = 99;
    print(get<u64, const 64>(small, 3));
    print(get<u64, const 256>(large, 3));
}
```

There is no stored capacity. The index operation still requires safety
checking unless the compiler proves it safe. This is a direct-index table,
not a proposed hashing library; a hash table can use the same parameter for
its slots and occupancy arrays without repeating that capacity in its type.

### 6.2 Ring buffer

The hand-written storage and cursor arithmetic repeat together:

```goose
struct Ring256 { slots: u8[256], head: i64, count: i64 }
struct Ring1024 { slots: u8[1024], head: i64, count: i64 }
fn advance256(head: i64) -> i64 { return (head + 1) % 256; }
fn advance1024(head: i64) -> i64 { return (head + 1) % 1024; }
```

Use the `Ring` definition in §3 and one insertion operation:

```goose
fn push<T, const N: i64>(r: Ring<T, const N>&, value: T) -> bool {
    if r.count == N { return false; }
    // Invariant: 0 <= head < N and 0 <= count < N.
    // Subtract before adding so head + count cannot overflow.
    var tail: i64 = 0;
    if r.count >= N - r.head { tail = r.count - (N - r.head); }
    else { tail = r.head + r.count; }
    r.slots[tail] = value;
    r.count += 1;
    return true;
}
fn ring_example() {
    var a = default<Ring<u8, const 256>>();
    var b = default<Ring<u8, const 1024>>();
    print(push<u8, const 256>(a, 7));
    print(push<u8, const 1024>(b, 9));
}
```

The producer uses the compile-time N for both layout and wrap arithmetic.
The head/count remain runtime state. Public fields here make this an algorithm
example: callers must preserve its stated invariant. A production library
would supply matching pop/reset operations. Power-of-two masking can later
be selected with `const if`; the value-generic feature does not require it.

### 6.3 Reader specialized by record width

A one-field wire format has two supported versions. Its concrete schemas
remain explicit under the current record API:

```goose
struct Wire4 { value: u32 }
struct Wire8 { value: u64 }

// Hand-written wrappers to replace:
fn read4(at: i64, data: const u8[:]) -> u64, bool {
    let (r, ok) = read_record_le<Wire4>(at, data);
    return r.value as u64, ok;
}
fn read8(at: i64, data: const u8[:]) -> u64, bool {
    let (r, ok) = read_record_le<Wire8>(at, data);
    return r.value, ok;
}
```

Replace the width-named wrappers with one compile-time selection:

```goose
fn read_width<const W: i64>(at: i64, data: const u8[:]) -> u64, bool {
    const if W == 4 {
        let (r, ok) = read_record_le<Wire4>(at, data);
        return r.value as u64, ok;
    } else {
        const if W == 8 {
            let (r, ok) = read_record_le<Wire8>(at, data);
            return r.value, ok;
        } else {
            return 0, false;
        }
    }
}
// Call expressions: read_width<const 4>(at, data)
//                   read_width<const build::RECORD_WIDTH>(at, data)
```

W is a byte count, not a bit count. This library function defines unsupported
widths to return zero/false without reading input; it does not imply a language
constraint or a compile-time error facility. A W=4 instance contains only the
Wire4 path; W=8 contains only Wire8. Out-of-range offsets and short buffers
continue to use the builtin's failure behavior. The wrappers and runtime
width dispatch disappear; the two concrete schema declarations remain.
