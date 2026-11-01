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

## 3. Rebase footprint: exact proposed compiler touch points

The source anchors below refer to the full design's compiler baseline
`f22a70de6b63dc5ae5d3fc2b98d122c354a11235`. Estimates count physical added or
changed lines, including local comments, once per file; they are implementation
budgets, not an implemented diff or a guarantee. Only these eight compiler
files are planned to change. Six are existing files and two are new.

| File | Local change / existing anchor | Estimated lines |
|---|---|---:|
| `src/builtins.h` | Add `B_READ_RECORD_LE` to the X-macro table beginning at line 71, arity 2, explicit type argument flag, no grow/shrink/write flags. Place it outside contiguous native-capability dispatch ranges. | 2–4 |
| `src/typecheck.h` | Declare one checking helper beside `CheckBuiltin` at line 2488. | 2–4 |
| `src/typecheck_builtins.h` | One dispatch case in `CheckBuiltin`, whose existing `B_FROM_BYTES` case at line 389 already demonstrates typed multiple results. | 3–6 |
| `src/typecheck_record_read.h` **(new)** | Resolve/validate T, reject unsupported declarations, calculate checked width, check position then byte-slice arguments, set existing `Call::qtype`/`rettypes` and ordinary value/bool result provenance. | 90–140 |
| `src/codegen.h` | Declare one emitter beside `EmitBuiltin` at line 1374. | 2–4 |
| `src/codegen_builtins.h` | One dispatch case near `B_FROM_BYTES` at line 266. | 3–6 |
| `src/codegen_record_read.h` **(new)** | Evaluate arguments once in order, capture slice, create fresh zero result, emit one guard and integer byte assembly into ordinary result fields, return existing multiple-result temporaries. | 110–170 |
| `src/main.cpp` | Include the two new implementation headers before their builtin dispatchers; current checker/codegen builtin includes are at lines 22 and 38. | 2–4 |
| **Existing shared files subtotal** | **Six small local edits** | **14–28** |
| **New isolated files subtotal** | **Two implementation headers** | **200–310** |
| **Compiler total** | **Eight files** | **214–338** |

### Why no other compiler files are on the list

* Existing generic-call parsing already accepts `read_record_le<T>(...)`;
  the builtin table supplies the name and arity. No lexer/parser/resolver edits.
* The operation is an ordinary builtin `Call`, not a new AST node. Its concrete
  result type uses existing `qtype` and result lists; no persistent window
  metadata, clone visitor, dump format, new type identity or schema cache.
* Eligibility is deliberately shallow. Read the resolved `StructInst` fields
  and direct integer types; reject root/generic structs, field defaults and
  pads. Check `SStruct::declfields` for conditional fragments before relying
  on selected fields: `src/ast.h:1583` retains the original declaration after
  `SelectConditionalFields` (`src/typecheck_expansion.h:200`). Reject a
  conditional declaration even when one active branch happens to fit. Do not
  modify conditional selection to accommodate this builtin.
* Use `CodeGen::StructLayout` / `LayoutFields` at
  `src/codegen_types.h:259–290` unchanged. All allowed fields are ordinary
  integers, so cumulative input widths equal packed offsets. Assert agreement
  in the emitter; use established field naming/storage helpers to construct
  the result. The eligibility helper must not invoke codegen from typechecking.
* Return a fresh fixed value with existing temporary-result provenance, not
  input-rooted provenance. There is no new lifetime state or alias conflict
  rule. The builtin retains no pointer and calls no user code while reading.
  Existing argument evaluation/lifetime checks still apply while computing
  the slice expression itself.
* Existing `Call` traversal covers argument effects. The new builtin has no
  writes, growth, shrinking or callback effects and needs no BCE facts.
  Leave conservative optimization behavior unchanged. No special BCE,
  inlining, purity annotation or loop optimization is required to remove
  checks: the emitter does not generate per-field checks in the first place.
* Use byte loads and existing scalar bit conversions. No runtime, platform
  loader, native capability, C library ABI, build definition or worker code.
* Ordinary struct declarations/member access already support editor tooling.
  Do not add specialized hover/completion work for this builtin in v1.

The existing builtin enum has range-based dispatch (for example
`src/typecheck_builtins.h:25` and `:60`). Incorrect placement of a new entry
could enter the wrong handler. Append outside those ranges and test unrelated
native builtins; adding an enum item is not permission to renumber a runtime
protocol. The enum is internal compiler dispatch, not a wire format.

If implementation discovers a need to edit `ast.h`, `parser.h`,
`typecheck_flow.h`, `clone.h`, `bce.h` or the runtime, stop and revisit this
budget. Do not silently turn a 300-line record read into the borrowed feature.
The estimate assumes existing fixed-value construction and generic builtin
plumbing can be reused, as their current interfaces indicate.

### Tests and documentation are additional, not hidden compiler lines

Plan a new `test/record_read.py` of roughly 180–260 lines for generated-C and
native acceptance checks, fixtures/expected outputs totaling 120–200 lines in
`test/codegen/`, `test/errors_tc/` and `test/expected/`, and 2–5 lines of
`CMakeLists.txt` registration. Use the existing fixture runner unchanged.
Budget another 60–100 lines across `docs/reference.md`, `docs/stdlib.md` and
one small sample for the implemented API. These are **362–565 additional
lines**, making the estimated complete implementation/test/documentation
change **576–903 lines**, excluding this design document. Compiler footprint
and total change size should not be conflated.

### Expected recurring rebase cost

For upstream changes away from these six shared insertion points, expect a
normal automatic text merge followed by the focused tests. There are no new
syntax nodes or lifetime states to thread through upstream visitor changes.
Adding headers to `main.cpp` and cases to the builtin switches may conflict
with nearby upstream insertions; those should be small manual reconciliations.

When the builtin checker or codegen interfaces change, the isolated headers
still need semantic adaptation. Budget roughly 0.5–2 hours for an ordinary
nearby edit, including focused checks, and 0.5–1 day if upstream changes
fixed-value result construction, builtin argument checking or packed-layout
interfaces. These are planning allowances, not guarantees of clean rebases.
A major typechecker/codegen rewrite invalidates the estimate. Keeping most new
lines in two files reduces textual overlap; it does not eliminate dependence
on compiler internals.

## 4. Revised estimate and acceptance gate

Recommend **5–8 engineering days** for the complete trimmed v1, instead of
20–33 for the borrowed design. No work on Slipstream integration or a packed
word implementation is included.

| Work | Days |
|---|---:|
| Confirm builtin/result-construction path and eligibility rules | 0.5 |
| Implement checker helper and registration | 1–1.5 |
| Implement byte-decoding emitter and existing result plumbing | 1–1.5 |
| Boundary, rejection, generated-code and regression tests | 1.5–2.5 |
| API documentation, sample and review corrections | 0.5–1 |
| **Unrounded total** | **4.5–7** |

Round up to 5–8 for integration uncertainty. Most effort is now proving byte
conversion and construction behavior, not adding a borrow subsystem. Small
line count does not make incorrect failure initialization or signed conversion
harmless. If the fixed-result return plumbing cannot be reused as expected,
re-estimate before increasing the footprint.

### Required tests before claiming the implementation complete

1. **Range and failure:** N=42 with lengths 0, 41, 42 and 43; positions -1, 0,
   `len-N`, `len-N+1`, `len`, `len+1`, `INT64_MIN` and `INT64_MAX` where
   applicable. Exact fit succeeds, one byte short fails. Failure returns every
   field as zero, never a partially decoded record, and performs no input read.
2. **All allowed kinds:** independent byte fixtures for all eight integer
   types, both signed extremes, high-bit patterns and unaligned starts.
   Compare expected numerical/bit values, not only roundtrips. Decode the
   flattened 42-byte signature, 120-byte metadata and 20-byte memory record.
3. **Eligibility:** reject every excluded kind, empty/root/generic structs,
   pads, defaults, const fields, result qualifiers and conditional declarations
   under both build configurations. Accept aliases to eligible plain types.
4. **Evaluation and ownership:** side effects demonstrate position then data,
   each once; a position expression may resize its owner before the slice is
   evaluated. Input mutations after the read do not change the result; local
   result mutations do not change input. All input bytes, including neighbors,
   remain unchanged. Ordinary result returns, aggregate storage and multiple
   result uses need no special lifetime treatment.
5. **Output aliasing:** materialize into a fresh temporary before assigning a
   caller destination. Test a source slice derived from the destination's old
   bytes so output initialization cannot erase input before decoding. This is
   ordinary argument/result ordering, not a new write-through API.
6. **No hidden checks:** inspect the relevant emitted C function and any
   emitted helpers at O0 and O2. With runtime position/length, find one logical
   range predicate and no `GS_IDX`, slice-abort call or field range predicate
   in the decode. Include an unrelated dynamic index that retains its normal
   check. Verify no source pointer calculation or load precedes the guard.
7. **Portability/regressions:** run focused binary, builtin, fixed-struct and
   multiple-result tests with GCC/Clang; pure-buffer TinyCC smoke coverage.
   Check endian interpretation by exact fixture bytes. Do not claim execution
   on untested architectures. No unsafe-memory or shared-memory path is used.

Use temporary output directories with cleanup for generated C and binaries.
Performance evidence is optional for landing the primitive, but required
before claiming a Slipstream speed improvement. Compare against both existing
`binary::read_*` code and the current typed/native-copy path. Reading every
field can lose to lazy access when callers use only one field; the trim accepts
that cost in exchange for eliminating retained-view machinery.

## 5. What the owner gets, and does not get

The owner gets one explicit little-endian record-read operation, conventional
struct field names, a recoverable whole-record range test, and guaranteed
absence of per-field bounds checks. The proposed compiler changes are two
small helpers plus six local integration edits. The original full design
remains available for later reference; this document does not merge it with
packed word or begin its implementation.

The owner **does not get a live window view**. V1 copies all fields eagerly,
cannot update the original bytes, cannot describe arbitrary fixed offsets,
and requires a flattened integer wire struct. A local field read is cheap
because the bytes were decoded already. This is the central trade, not an
implementation detail to obscure under the old feature name. Use the public
name `read_record_le`, not `window_view`, if this trim is implemented.

If zero-copy, lazy loads or write-through are non-negotiable, this trim is not
a substitute. The original lifetime/type work becomes relevant again and the
5–8 day / 214–338 compiler-line estimate no longer applies. On the stated
priority of small compiler footprint and easier rebases, recommend the checked
snapshot now and defer true borrowed views until measured need justifies them.

Validation of this design revision: the original brief/design and the builtin,
layout, conditional-field retention and include sites named above were read.
The touch-point estimates were summed and the document was checked with
`git diff --check`. No implementation, compiler build, benchmark or runtime
test was performed, and no build artifacts were created.
