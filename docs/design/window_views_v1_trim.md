# Window views: minimal v1 trim

Status: proposed, design only. Owner ruling of November 1, 2026. This document
revises [window_views.md](window_views.md), committed at `96692098`, to minimize
the fork's compiler changes and recurring rebase work. The original remains the
full design and source survey. Its facts stand; changes to its decisions are
identified below.

## 1. The smallest useful slice

**Recommend one checked record-read builtin returning an ordinary value. Do not
implement a borrowed window type in v1.** This is an intentional reduction of
the product contract, not a claim that copying is zero-copy viewing. It keeps
layout declared once, one recoverable extent check, and named field reads
without further bounds checks. It gives up lazy access and in-place writes.

Removing only mutable views would not remove all the work: a new borrowed type
still needs lifetime propagation, field projection, call rules, cloning and
codegen support. An eager integer-only snapshot needs none of those mechanisms.
Slipstream already copies its 42-byte signatures and 120-byte metadata through
native adapters. This smaller operation matches that consumption pattern when
the input is an ordinary byte slice. It does not replace those adapters or
promise a speedup over them.

### Declaration and supported types

Use existing `struct` syntax. There is no `window` keyword, offset annotation,
new AST node, new type category, or schema registry. The builtin accepts a
nonempty, nongeneric, non-root ordinary struct containing only direct fields of
`u8`, `u16`, `u32`, `u64`, `i8`, `i16`, `i32`, or `i64`. Type aliases resolving
to those types are accepted; index types and varints are not. All fields must
be ordinary writable fields with no defaults. Reject pads, conditional field
fragments, nested records, arrays, bools, floats, references and other types.
Reject qualified result types and generic struct instantiations in v1.

Fields occupy their widths consecutively, in declaration order, with no gaps.
Extent N is the checked sum of those widths. It must be positive and fit the
compiler's supported object-size limit and signed i64. There are no user offset
expressions or separately declared total extent. Existing packed struct layout
must agree with that sum; use its descriptor when emitting the result.

For Slipstream's signature, flatten the three `Types` pairs:

```goose
struct SignatureRecord {
    params_pos: u32, params_len: u32,
    results_pos: u32, results_len: u32,
    fields_pos: u32, fields_len: u32,
    parent: u32, canonical: u32, group_size: u32, group_index: u32,
    kind: u8, final_byte: u8
}
```

This is 42 bytes. `final_byte` remains a byte until the application validates
0/1. The existing `Signature` type cannot be passed directly because it has
nested structs, defaults and a bool. A dedicated wire record is intentional.
The 120-byte metadata can use a flat 23-field integer record without defaults;
the 20-byte memory-limit record needs three fields. No arrays or nested-layout
support are required to express these three layouts on day one.

### Creation, failure, and reads

Proposed builtin (not available in the baseline compiler):

```text
read_record_le<T>(at: i64, data: const u8[:]) -> T, bool
```

Position precedes data deliberately. Evaluate both exactly once, left to right:
first the scalar position, then the byte-slice expression. Once the slice has
been captured, the builtin makes no user calls before finishing its reads.
This avoids retaining an input pointer across evaluation of a later arbitrary
position expression that could resize the owner. A caller with a complex
position can also calculate it in a local. Accept ordinary array-to-slice
adaptation under existing argument rules; never accept an integer handle,
`UnsafePtr` or a shared capability as the buffer.

```goose
fn signature_kind(data: const u8[:], at: i64) -> u8, bool {
    let record, ok = read_record_le<SignatureRecord>(at, data);
    if !ok { return 0, false; }
    if record.final_byte > 1 { return 0, false; }
    return record.kind, true;
}
```

The builtin checks `start <= length && N <= length - start`, with position
converted to unsigned and subtraction short-circuited. Negative positions,
extreme i64 values and short buffers return an all-zero record and false.
Success decodes every field and returns true. Failure neither reads source
bytes nor traps. No pointer arithmetic occurs until success. There is no
cursor, partial record, semantic validation, field initializer execution or
allocation beyond normal fixed-value storage.

Because every permitted result bit pattern is valid, the failure record is
safe even if the caller ignores the bool. A caller must still check it to
interpret the result correctly. This **changes the full design's rejection
of `(view, bool)`**: this result is a self-contained value, never an invalid
view requiring correlated validity tracking or later null checks.

Read `record.field` with ordinary struct access. All input bytes are consumed
inside the builtin; no source borrow escapes. The result can be passed,
returned, stored, copied or used after the input is resized under ordinary
value rules. It is a snapshot and never observes later buffer changes.

### Writes and byte order

There is **no write-through API**. A mutable local `var record` permits ordinary
field assignments, but they change only the local value. There is no automatic
writeback and no record-write builtin. Callers retain their existing explicit
buffer-writing code where needed. Validator reads are the day-one use case.

Little-endian only, fixed by the builtin name. There is no endian argument or
per-field choice. Assemble unsigned bits from bytes and use existing
bit-preserving integer conversion rules for signed fields. Do not cast an
unaligned byte pointer to a struct or a multi-byte integer pointer. The source
may be unaligned. A big-endian host must still decode little-endian input.

For a two-field example `struct PairRecord { a: u32, b: u16 }`, the lowering
is conceptually:

```c
int64_t at = evaluate_position_once();
Slice source = evaluate_slice_once();
PairRecord value = {0};
bool ok = false;
uint64_t start = (uint64_t)at;
uint64_t length = (uint64_t)source.len;
if (start <= length && UINT64_C(6) <= length - start) {
    const uint8_t *p = source.data + start;
    value.a = (uint32_t)p[0] | ((uint32_t)p[1] << 8)
            | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
    value.b = (uint16_t)((uint32_t)p[4] | ((uint32_t)p[5] << 8));
    ok = true;
}
/* return value, ok using existing multiple-result construction */
```

One logical range predicate can involve two comparisons. Its field loads have
no checks at O0 or optimized settings. Later member reads have no checks
because they read an ordinary local struct, not because a persistent view
carries a proof. The checker verifies the eligible layout; codegen emits
constant-offset byte loads within that extent. Do not route through ordinary
slice indexing and hope BCE removes the checks. No runtime helper or new
runtime ABI is needed. Optimization may remove unused loads; v1 does not
promise to do so, nor does it promise a single load per field at O0.

## 2. Cut list and changed decisions

Every row is deferred out of this v1. A return condition calls for a separate
proposal and estimate, not an automatic expansion of this implementation.

| Cut from the full design | Reason | Condition for reconsideration |
|---|---|---|
| Borrowed window type and scoped `if window` binding | Snapshot values remove new lifetime/proof state and parser grammar. | Measured copy/materialization cost makes zero-copy access necessary. |
| Mutation through a view and compound writeback | Validator reads do not justify alias analysis or wire lvalues. | A concrete in-place decoder/patcher needs it and ordinary checked writes are inadequate. |
| Exclusive borrows, alias conflicts and reborrow suspension | No input reference escapes the builtin. | A retained borrowed representation is approved. |
| Window parameters, custom call ABI and escape restrictions | Ordinary structs already have all required value/call behavior. | Borrowed windows become necessary. |
| Explicit offsets, gaps, pads and total extent | The target records are consecutive packed scalars; sequential layout needs no new grammar. | A real target record has reserved gaps or offset placement that flattened byte fields cannot reasonably express. |
| Nested records and static/dynamic sub-windows | Flattening the three signature pairs is sufficient. | Repeated production layouts demonstrate enough nesting burden to justify recursive eligibility/lowering. |
| Fixed byte-range fields | Would add array-copy paths; surveyed day-one fields are integers. | A named fixed byte payload is required by an adopted record. |
| Header-plus-tail binding, window bytes and split certificates | There is no retained header borrow to split. | A borrowed API is justified; ordinary checked slicing remains available now. |
| Conditional fields and configurable schemas | Fixed ABI records should not silently change across build definitions. | A concrete configuration-dependent record has an explicit compatibility policy. |
| User offset/extent constant expressions | No offset/extent syntax survives; width comes from integer field types. | Explicit layouts are brought back. |
| Big-endian and mixed-endian records | Surveyed target records use little-endian on the supported deployment. | A real adopted input requires another order; consider a separate builtin before grammar. |
| Floats | Not present in these three records; avoid another conversion/test family initially. | A fixed-record consumer needs f32/f64, with bit-preservation tests. |
| Packed-word fields and bit-field lvalues | Not needed for record extent checking; keep the other design independent. | Packed word exists and a record needs it; raw integer fields suffice meanwhile. |
| Bool, enums and validated representations | An extent check cannot establish their value invariants. | A separate fallible semantic conversion design is justified. |
| Generic schemas and defaults | They add eligibility and instantiation cases with no day-one benefit. | Actual schema reuse needs them; defaults must never run as decoding side effects. |
| Reflection, fingerprints and layout-specific LSP support | Ordinary struct tooling is sufficient for the trimmed surface. | Explicit/configurable wire schemas return. |
| Whole-record writing/serialization | It is not needed for the validator's input path. | A concrete writer requires it and the code-size budget is reconsidered. |
| Shared-memory adapters, raw pointers and FFI view parameters | This builtin accepts safe ordinary byte slices only. | An independently approved lifetime/capability design supplies safe shared borrowing. |

Changes to settled decisions are therefore explicit: named **window** layouts
become ordinary named structs; explicit offsets become sequential offsets;
borrowed lazy field access becomes eager decoding; scoped failure becomes a
safe value/bool result; integer kinds remain but other field kinds are cut;
mutable views are removed; endian defaults/overrides become little-endian only;
constant/conditional schema support is removed. This is not a source-compatible
subset of the proposed syntax. Neither proposal has shipped, so there is no
implemented API to migrate.

The already-excluded serialization framework, LEB handling, refillable reader,
atomics, general ownership changes, object overlays and arbitrary pointer
conversion remain excluded. `binary::Reader` and existing fixed-width readers
stay available. The original Slipstream/native-ABI caveats still apply.
