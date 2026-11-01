# Fixed-size window views (v1)

Status: proposed, design only. November 2026. For Joshua's Goose fork; no
compiler or library behavior is changed by this document.

A window view names fields in a fixed extent of a byte buffer. Creation checks
that extent once and takes a scoped borrow. Every named field access thereafter
has a compile-time extent proof, including at `-O0`. There is no record copy,
allocation, field bounds check, or dependency on successful optimizer inlining.

This is separate from the **packed word** proposal. Packed word names bits in
a register-sized value; window views name fields in buffer bytes. Their one
integration point is loading or storing a packed word's backing integer
(section 8). Neither proposal depends on implementing the other first.

## 1. Scope and evidence

V1 handles byte buffers containing fixed-size records, including unaligned wire
records. It is not a serialization framework, a pointer cast, an object overlay,
or a replacement for a refillable streaming reader. LEBs, strings with encoded
lengths, and variable record bodies remain application/library parsing work.
The creation failure branch is ordinary control flow; malformed extents never
trap. Successful creation proves extent, not protocol validity.

### 1.1 Compiler and library baseline

Goose references below are pinned to
`f22a70de6b63dc5ae5d3fc2b98d122c354a11235`, the base of this design branch.
Line numbers refer to that revision, not future implementation files.

| Existing machinery | Source and consequence |
|---|---|
| Slice representation | `src/codegen_types.h:584` and `:591` emit `{ element *data; int64_t len; }`. Capture both once before validating a window. A slice header is not an ownership token. |
| Element access | `src/codegen_values.h:646`, especially `:677`, emits `GS_IDX` unless `nobc` or a fixed-array literal index proves safety. `src/runtime/runtime.h:249` defines the unsigned index test and failure call. |
| Slice formation | `src/codegen_values.h:2014`, especially `:2034`, emits a low/high/length guard followed by `gs_abort(GS_E_SLICE, ...)`. Merely spelling `buffer[at..at+N]` is not a recoverable constructor. |
| Existing BCE | `src/bce.h:1` describes the difference-constraint pass and `nobc` marking; `:2481` and `:2652` mark proven indexes/slices. Useful for ordinary indexing, but window correctness must not depend on this optimization. |
| Packed layouts | `src/codegen_types.h:259` (`LayoutFields`) accumulates offsets using `FixedSize`; `:286` caches `StructLayout`; `:300` computes fixed sizes. Reuse scalar widths, layout descriptors and member lookup conventions, not a cast to a C struct or the sequential placement policy. |
| Declaration machinery | `src/ast.h:416` declares `Field`; `src/parser.h:563` and `:594` parse structs and field lists. `src/typecheck_expansion.h:179` and `:200` select configuration-dependent fields. |
| Constant arithmetic | `src/typecheck.h:864` (`ConstIntOrError`) and `src/typecheck_exprs.h:2643` (`ConstIntValue`) supply the integer expression subset already used for array lengths. |
| Borrow/lifetime analysis | `src/typecheck_flow.h` tracks roots, escaping references, and shrink effects; `:3153` explicitly distinguishes lifetime bounds from retargeted storage. Views need new borrow effects, not just a new codegen type. |

`stdlib/binary.goose:8` already has the right overflow-safe extent predicate:
convert the position to unsigned, test it against length, then compare width
against `length - position`. `read_bytes` at line 14 returns an empty slice and
false on failure. Fixed integer readers at lines 30–98 return a value and a
success flag; lines 19–24 assemble endian-specific integers from byte accesses.
Those accesses still go through ordinary indexing unless BCE proves them safe.
The float readers at lines 62–68 use bit conversions, preserving NaN payloads.

`binary::Reader` at line 115 is a cursor over an existing complete slice.
Its reads advance only on success (lines 118–126), `skip` checks the range
(line 205), and `subreader` returns a bounded child reader (line 213). Keep all
of these APIs. They do not provide a named record layout or a checker-enforced
absence of per-field checks. They also do not themselves implement refillable
streaming. The survey's older list of missing binary readers is historical:
the pinned compiler already has `read_u64le` and float/big-endian readers.

House style follows [const_for.md](const_for.md): explicit v1 scope, grammar,
specialization rules, costs, and deferred extensions. Like
[scope_exit_cleanup.md](scope_exit_cleanup.md), this document separates existing
mechanisms, proposed semantics, implementation consequences, and risks. It does
not mistake an older survey's implementation-status notes for current status.

### 1.2 Three actual Slipstream records

Slipstream references are pinned to
`781e53d2e10ebe8d9ac415c350f25081c6127b1b` in
`/home/dev/Projects/slipstream`. Only tracked source was read; unrelated local
experiment files were not touched. The Goose survey on
`survey/goose-for-slipstream` supplied context, not a substitute for this survey.

1. **Signature, 42 bytes.** `src/model.goose:5` declares `Types { pos: u32,
   len: u32 }`; `:6` declares `Signature` with three such pairs, four `u32`s,
   `kind: u8`, and `final: bool`. `validation/context.h:11` mirrors it as ten
   `uint32_t`s followed by two bytes; `validation/context.c:15` asserts 42 bytes.
   `src/parallel.goose:69` publishes `bytes_of(m.types)` to the native snapshot.
   `src/model.goose:205` either indexes the local typed array or calls
   `ss_validation_signature` into a local struct. That C accessor at
   `validation/context.c:85` checks the sealed context/index and copies 42 bytes
   from `offsets[3] + index * 42`. This is the running layout below.
2. **ValidationInfo, 120 bytes.** `validation/validation.goose:2` declares
   thirteen `u32` counts (bytes 0–51), seven `i64` values (52–107), and three
   trailing `u32`s (108–119). `validation/context.h:5` mirrors it and
   `validation/context.c:14` asserts its size. `src/parallel.goose:46` builds
   it; `validation/context.c:45` copies it into the native context; workers
   call `ss_validation_info` at `src/parallel.goose:88`. That accessor checks
   context/sealing before copying at `validation/context.c:65`.
3. **Memory limits, 20 bytes.** `src/model.goose:17` declares `FactMemoryLimit`
   as `u64 minimum`, `u64 maximum`, `u32 flags`, at offsets 0, 8, 16.
   `validation/context.h:15` mirrors it. `src/parallel.goose:78` publishes
   the array as bytes; `src/model.goose:93` uses the native memory accessor
   for shared metadata. `validation/context.c:99` checks the index and copies
   20 bytes from table 11. Widths 42 and 20 are also in
   `validation/validation.goose:19` and `validation/context.c:13`.

These are real fixed native records, **not three existing Goose byte-slice
parsers repeating a check per field**. Their current accessors already check
once and copy a record. Window views could remove a copy when an appropriately
borrowed byte buffer is available; they do not automatically replace the native
handle, sealing, ownership, or publication checks. No speedup is asserted.
The current native layout is host-endian, used on Linux x86-64; declaring a
little-endian window matches that deployment, not an arbitrary host ABI.

Wasm section headers are not fixed records: `src/module.goose:297` reads the
section size with `uleb`, then checks it against the current section end. Do
not force that path into a fixed header. Likewise the 64 KiB refill buffer in
`src/parallel.goose:93` must not be refilled while a view into it remains live.
Cross-refill records need bounded staging or the existing streaming path.

## 2. Declaration and layout

Choose a **named nominal window type with explicit offsets and total extent**.
An anonymous checked slice with generated accessors saves a declaration but
leaves layout identity, endian choice, nested reuse, and proof sharing scattered
among helpers. A named schema is independently checkable and useful in function
signatures. There are no generated user-visible getter/setter functions.

All Goose snippets containing `window` below are proposed syntax, not runnable
examples on the baseline compiler.

```goose
window TypeSpanWire(8, little) {
    pos: u32 at 0,
    len: u32 at 4
}

window SignatureWire(42, little) {
    params: TypeSpanWire at 0,
    results: TypeSpanWire at 8,
    fields: TypeSpanWire at 16,
    parent: u32 at 24,
    canonical: u32 at 28,
    group_size: u32 at 32,
    group_index: u32 at 36,
    kind: u8 at 40,
    final_byte: u8 at 41
}
```

`final_byte` deliberately is not `bool`: any byte pattern must be loadable
without invoking a language boolean representation assumption. The application
checks that it is 0 or 1 before interpreting it as the protocol boolean.

Grammar additions, using existing type and expression grammars:

```text
window-decl := "window" ident "(" const-int "," order ")" "{" fields "}"
order       := "little" | "big"
field       := ident ":" field-type "at" const-int ["endian" order]
fields      := comma-separated fields and existing const-if field fragments
```

Recognize `window` contextually at declaration starts and following `if`;
`at`, `endian`, `little`, and `big` are contextual within these productions.
Preserve identifiers with those spellings elsewhere. Qualified type names and
imports behave like struct names. V1 does not allow generic window declarations,
methods inside the declaration, defaults, constructors, inheritance, or pads.
Free functions may take window borrows (section 4).

The declared extent `N` is required and is in `1..INT64_MAX`, further limited by
the target's addressable object-size limit. Empty field lists are allowed but
still require a positive extent. Zero-length windows are deferred to avoid
introducing null/one-past successful-handle cases. Gaps and trailing reserved
bytes are legal and untouched. No implicit alignment or field reordering occurs.
For each active field at offset `O` with width `W`, the checker requires
`0 <= O <= N` and `0 < W <= N - O`. Active fields may not overlap, including
nested records' entire extents. Reject duplicate active names and recursive
by-value nesting. There are no union/overlay fields in v1.

### 2.1 Supported field kinds

| Kind | V1 decision and access semantics |
|---|---|
| `u8/u16/u32/u64`, `i8/i16/i32/i64` | Yes; widths 1/2/4/8, signed values interpreted as two's-complement bits. Read yields a scalar; write stores exactly that width. |
| `f32`, `f64` | Yes; read/write IEEE bits via the existing bit-conversion machinery, never a numeric integer-to-float cast. Reject targets without the required representation. |
| `u8[K]` | Yes for positive constant K; field access yields a borrowed byte slice of known length K, not a copied array. Dynamic indexing on that slice retains ordinary bounds checks. |
| Another window type | Yes; access yields a child borrow with statically proved extent. No record is copied and no new bounds check runs. |
| A packed word | Deferred integration, specified in section 8; not a prerequisite for v1. Use the raw backing integer until that feature lands. |
| Other arrays, structs, enums, bool, references, slices, strings, varints, resources | No. They may have validity/lifetime/representation constraints not justified by an extent check. |

A byte-range assignment requires a fixed `u8[K]` value with matching K and
copies exactly K bytes. An arbitrary slice assignment is rejected; the caller
may explicitly check its length and use ordinary slice copy facilities. There
is no whole-record assignment, equality, implicit serialization, `bytes_of`,
`from_bytes`, raw-pointer conversion, or normal struct construction for a
window. Scalar/nested-field access uses `.`. Taking `&v.scalar` is rejected:
wire fields may be unaligned and have a non-native endian representation.
Compound scalar assignments load once and store once; they are non-atomic.

### 2.2 Constants and conditional fields

Offsets, extents, and byte-range lengths accept the existing integer constant
expression subset used for array sizes, including global constants and
`build::NAME`. They are not restricted to literals. Reuse its name resolution,
cycle detection and arithmetic overflow diagnostics; do not add arbitrary
compile-time calls or accept an expression merely because optimization folds
it. After evaluation, validate nonnegative offsets and positive widths/extents
without overflow, using subtraction or wider checked arithmetic. A typed u64
constant beyond the accepted extent range is an error, not a narrowing cast.

`const if` in field lists has existing selection semantics: both branches
parse; only the active branch is resolved, checked, and reflected in layout.
Only configuration-dependent conditions are admitted; no type parameters or
runtime conditions. Explicit offsets never slide when a field is excluded:
its bytes become a gap within the explicitly declared extent. To reduce total
extent across configurations, select a different constant for N as well. An
active field outside that N is rejected. This differs intentionally from
sequential packed struct layout, where an excluded field consumes no space.

For example, a debug field at byte 40 in an N=44 layout may disappear while
bytes 40–43 remain reserved. Setting N=40 in that configuration removes that
reserved tail. Cache keys and layout fingerprints must include evaluated N,
active field names/types/offsets/widths/endian choices and nested fingerprints.
Validate these across FFI or persisted data configurations. No runtime schema
fingerprint check is injected. `fields<T>` remains struct/variant-only in v1;
window reflection is deferred rather than accidentally enabling construction
or reference-taking accessors that cannot work for wire fields.

## 3. Creation and failure

Use a **scoped checked binding**, with a normal failure branch:

```goose
fn signature_kind(data: const u8[:], at: i64) -> u8, bool {
    if window sig = SignatureWire(data, at) {
        if sig.final_byte > 1 { return 0, false; }
        return sig.kind, true;
    } else {
        return 0, false;
    }
}
```

```text
window-if := "if" "window" ["var"] ident ["," ident]
             "=" window-type "(" expr "," expr ")" block ["else" block]
```

The first binder is a read-only borrow by default. `var` requests a mutable
borrow and requires a writable byte slice. The optional second binder is the
remaining slice after the header (section 5). The slice expression and signed
i64 position expression are evaluated exactly once, in that order. Hold a
temporary borrow while evaluating position so its evaluation cannot invalidate
an already captured buffer. Array-to-slice adaptation follows existing rules;
no copying conversion is allowed. Validation has no side effects on buffer or
cursor. The true branch alone introduces the binders. Failure introduces no
invalid handle and leaves the caller free to return its own error. Omitting
`else` means skip the body on failure. This is a statement in v1, not a value
expression; ordinary `return ... from`, `return`, `break`, and `continue` are
allowed with the usual control-flow rules.

Recommend this over `(view, bool)`: a zero/default view would need either a
check on every access, or new boolean-correlated definite-validity analysis
across arbitrary tuples. An optional value is a viable later convenience, but
should not add a null trap to the core feature. Scoped success binding keeps
the proof and borrow lifetime explicit without changing the meaning of an
ordinary boolean. It fits a validator's error return discipline even though
it is not the binary library's tuple API. No cursor advance is implicit.

## 4. Borrowing, mutation, and calls

A window describes bytes owned elsewhere. It neither owns nor copies them and
has no destructor, runtime borrow registry, or release call. The borrow ends
at the success block's exit, including early structured exits. V1 handles are
not first-class values: no rebinding, assignment, storage in aggregates,
returning, closure capture, globals, or thread arguments. Copies of scalar
fields can escape normally. Byte slices derived from fields/tails cannot
escape the binding block in v1, even if the backing storage lives longer.
This conservative rule can be relaxed later with explicit lifetime design.

Read-only windows and ordinary readers may coexist. While any read-only
window lives, writes through overlapping aliases are rejected; `const` does
not merely freeze the spelling of the handle. A mutable window excludes
other reads and writes of its borrowed region. Parent access is suspended
while a conflicting child reborrow is live. Read-only child reborrows can
coexist; mutable child reborrows are exclusive. An owner cannot shrink, clear,
replace, relocate, free, or refill its backing storage during either kind of
borrow. V1 conservatively rejects even growth of the source owner while the
window lives. Rebinding an alias must not erase the old borrow root.

Implement root-based conservative conflicts first: independently constructed
windows into the same owner conflict if either is mutable, even when their
positions happen to differ at runtime. Do not promise a general arithmetic
alias prover. The compiler can prove disjointness for the built-in header/tail
split and for nonoverlapping named fields of the same parent. Use those
certificates to permit sibling field reborrows. Unknown aliases are treated
as potentially overlapping; an implementation that cannot prove safety must
reject the call, not insert hidden field checks or silently permit access.

Functions can receive a borrow using the existing reference notation with a
window target: `v: const SignatureWire&` or `v: SignatureWire&`. These denote
compiler-recognized wire borrows, **not** a normal Goose/C struct reference.
Only a live matching window or child reborrow can supply them. Such parameters
carry extent, permission and root provenance in checker metadata; their C
representation is a byte pointer. Scalar accesses in a separately emitted
callee need no extent guard. The call borrows for the call duration; effects
through other arguments, captured variables, globals and transitive calls
must respect the active loan. External functions, indirect function values,
optional/relative references to windows, and exported window parameters are
rejected in v1. This limits the alias-analysis and ABI surface while allowing
ordinary direct helper functions without mandatory inlining.

These rules are additional checker work. Existing slice lifetime/shrink
tracking alone does not establish exclusive access. No `restrict` annotation
is required for the cost guarantee. Ordinary reference behavior elsewhere
must remain unchanged.

Safe shared-memory capabilities are not byte slices and cannot be converted
by this feature. Direct construction from `SharedView`, `SharedAccess`, an
integer address or `UnsafePtr` is rejected in v1. A later shared adapter must
hold an ordinary shared borrow for the entire window lifetime and exclude
atomic storage. In particular this proposal does not expose Slipstream's
native sealed context as a Goose buffer or bypass worker isolation.

## 5. Header plus tail and sub-windows

The optional second binder performs a checked split without a second check:

```goose
if window header, tail = SignatureWire(packet, at) {
    // header covers [at, at + 42); tail covers [at + 42, packet.len).
    if header.params.pos as u64 > tail.len as u64 { return false; }
    // Decode variable data using ordinary checked slice/streaming operations.
} else {
    return false;
}
```

This is an illustration of a header/tail buffer API, not a claim that
Slipstream signatures store their referenced type pools immediately after
the signature. `tail` is `const u8[:]` by default, or `u8[:]` under `var`.
Header and tail inherit one backing lifetime but have certified disjoint
regions. Their simultaneous mutation is permitted in the mutable split; the
original source aliases remain unavailable. No owner metadata is resized.
The prefix before `at` is not exposed. The tail length is `len - at - N`,
which is safe after the creation proof. Its descriptor is generated only
when requested; it is not stored inside every window handle.

A nested declared field such as `sig.params` is an unchecked **statically
proved** child projection: offset 0 and length 8 fit in length 42. It inherits
permissions. Taking a child borrow never rechecks the parent extent.

Also provide the contextual operation `window_sub<T>(parent, OFFSET)` inside
a checked binding's success block. OFFSET must be a constant expression;
check `0 <= OFFSET` and `extent(T) <= extent(parent) - OFFSET` statically.
It yields a scoped child borrow, bound with `let child = ...`, and is a compile
error for an out-of-range constant. The child's borrow lasts to the enclosing
lexical block's end; a nested block can shorten it. Mutability is inherited
from the parent, with ordinary const qualification allowed to downgrade it.
A mutable child suspends overlapping parent access; it does not imply that
arbitrary overlapping fields are allowed within a declaration.

For a runtime position, use
`if window child = ChildWire(window_bytes(parent), position) { ... }`.
`window_bytes(parent)` is an intrinsic slice reborrow of exactly the parent's
extent, requiring no check. The new creation performs one range check against
that extent. Under `if window var`, it needs a mutable parent. The temporary
slice and child are one reborrow chain, not two independently conflicting
loans. Access to a parent cannot outlive its original creation scope.
Dynamic indexing into byte fields/tails remains ordinary checked indexing;
"no per-field checks" does not mean arbitrary dynamic indexes are unchecked.

## 6. Byte order and generated code

An explicit declaration default of `little` or `big` is mandatory. There is
no host/native default. A scalar field can override with `endian big` or
`endian little`; one-byte and byte-range fields have no meaningful order and
reject an override. Nested windows use their own declared order and reject
a parent override on the nested field. Thus embedding a layout cannot silently
change its interpretation.

Below is representative generated C, not an added runtime API. `N=42`.
The source is a valid Goose slice whose length is nonnegative and whose
storage remains live by the borrowing proof.

```c
/* data expression and position expression evaluated once, in source order */
const uint8_t *base = source.data;
int64_t len = source.len;
int64_t at = position;
uint64_t start = (uint64_t)at;
uint64_t length = (uint64_t)len;
if (start <= length && UINT64_C(42) <= length - start) {
    const uint8_t *sig = base + start;
    /* sig.group_size, offset 32, little endian; no GS_IDX or range helper */
    uint32_t group_size = (uint32_t)sig[32]
        | ((uint32_t)sig[33] << 8)
        | ((uint32_t)sig[34] << 16)
        | ((uint32_t)sig[35] << 24);
    /* optional tail only: { base + start + 42, len - at - 42 } */
    /* user's success statements */
} else {
    /* user's ordinary error-return / fallback statements */
}
```

The two short-circuit comparisons are **one logical range check**, not a
promise of one machine comparison or branch. Negative positions fail via
unsigned conversion; `INT64_MIN`, `INT64_MAX`, and too-short buffers fail
without overflowing `at + N`. No pointer arithmetic, including arithmetic on
a null empty-slice pointer, occurs before success. Positive N guarantees a
successful slice has usable backing storage. An exact-end tail can be empty
and use a legal one-past pointer. If static facts prove creation valid, the
compiler may omit its guard; the API still has the same failure semantics.

For the mutable variant, writing `sig.group_size = value` emits:

```c
uint32_t x = value;             /* evaluated once, ordinary type rules */
sig[32] = (uint8_t)x;
sig[33] = (uint8_t)(x >> 8);
sig[34] = (uint8_t)(x >> 16);
sig[35] = (uint8_t)(x >> 24);
```

Use unsigned assembly for all integer widths, then existing bit-preserving
conversion helpers for signed results and floats. Store signed values through
their unsigned bit representation; no signed left shifts or invalid shifts
by the word width. Bit conversions preserve float payloads through a plain
load/store; subsequent floating arithmetic has normal Goose semantics.

Byte assembly/stores are the portable baseline, safe at any alignment and
without C effective-type violations. They contain no bounds checks even at
O0, though O0 may retain multiple byte operations. A native-endian constant-size
`memcpy` plus compile-time-selected byte swap is an allowed equivalent lowering;
never cast the byte pointer to an unaligned `uint32_t*`. On little-endian
x86-64, optimizing compilers can normally combine a little-endian field into
one unaligned load/store; a big-endian field may need a swap. This is a codegen
expectation to measure, not an ISA instruction-count promise. No runtime endian
branch is permitted. TinyCC may produce slower byte assembly; v1's pure-slice
semantics require no unsupported native shared-memory operation.

### 6.1 Checker proof, not optimizer hope

For a field read/write to lower to a dedicated unchecked operation, require:

1. Its declaration has a concrete N, O, W and order; `O <= N`, `W <= N - O`
   were checked without arithmetic overflow after conditional selection.
2. Its handle is dominated by successful creation, a proved nested projection,
   a proved constant sub-window, or a parameter supplied from such a handle.
3. The captured base still denotes the same live backing storage. All aliases,
   calls and control-flow joins preserve the scoped borrow; no shrink, free,
   relocation, escape or permission upgrade occurred.
4. A write has mutable permission; byte conversions are valid for all possible
   field bit patterns, or semantic validity is left to explicit user checks.
5. Derived extents compose: `child O + field O + W <= parent N`. Runtime
   position validation establishes `start + N <= len` mathematically; emitted
   code never needs to calculate that sum before the check.

Introduce checked-layout metadata and dedicated window-create/projection/
load/store nodes. Codegen consumes these facts directly; it must not synthesize
ordinary unchecked indexing from arbitrary user expressions or depend on
`binary::range_ok` being inlined. A callee parameter's type is its proof
contract. Clone/specialization/flow-join machinery must preserve the metadata.
The ordinary BCE pass still applies to all unrelated indexes, including a
negative-control dynamic index in tests. Bounds safety is invariant under
buffer contents changing through an authorized mutable borrow; protocol
invariants are not inferred or cached from creation.

## 7. Diagnostics and deliberately limited surface

Diagnostics should point both to the bad offset/width and its enclosing extent;
for overlaps, cite both fields. Report active configuration when a `const if`
selection causes a layout error. Reject cyclic nesting before size recursion.
For conflicting access, cite creation, alias root, and the invalidating write,
resize, call or escape. Out-of-scope binders use ordinary name diagnostics.

V1 deliberately defers general serialization, record constructors, inferred
sequential offsets, overlay unions, zero-sized records, generic schemas,
reflection, arbitrary scalar arrays, persistent view values, FFI view parameters,
shared-memory adapters, and a fallible tuple constructor. The native layout of
an ordinary struct remains distinct from this explicit wire schema. Supporting
an extra kind is a proof and conversion question, not just a parser allowance.

## 8. Boundary with packed word

When the separate packed-word feature exists, admit a packed-word field only
if it has a fixed backing integer of supported width and every backing bit
pattern is a valid value. Otherwise retain the raw integer and an explicit
fallible application conversion. Width comes from that backing integer;
byte order comes from the window field, while bit numbering and bit-field
validation belong entirely to the packed-word design.

Read the backing integer once, apply the packed-word value operations, then
write the backing integer once. A future expression like `view.flags.ready = x`
must lower as a read/modify/write of that field, preserving its other bits and
all neighboring bytes. It is not atomic. Do not take references to individual
bits or redefine packed-word syntax here. Integration tests and an incremental
estimate appear below, but v1 implementation and adoption must work without
this extension.

## 9. Implementation phases and rough size

Estimates are engineering days for someone familiar with this compiler,
including local iteration, not elapsed dates or measured code sizes. The
checker/alias work is the dominant uncertainty. Each phase names existing
files to extend and new files where separation would help review. Do not land
mutable windows with a weakened borrowing contract to meet these estimates.

| Phase | Files and work | Rough size |
|---|---|---|
| 1. Syntax and identity | `src/parser.h`, `src/ast.h`, `src/resolve.h`, `src/clone.h`, `src/dump.h`; contextual declaration/creation grammar, window type identity, fields, source locations, new nodes and traversal. `src/lexer.h` only if lookahead/token handling requires it. | Medium, 2–4 days |
| 2. Layout checking | New `src/typecheck_windows.h`; wire it through `src/typecheck.h`, `src/typecheck_types.h`, `src/typecheck_nodes.h`, `src/typecheck_exprs.h`, `src/typecheck_expansion.h`, `src/type_queries.h`. Validate kinds, constants, overlap, cycles, endian, const-if, and layout fingerprints; factor reusable width/layout descriptors with `src/codegen_types.h`. | Medium, 3–5 days |
| 3. Scoped borrows and effects | `src/typecheck_flow.h`, `src/typecheck_calls.h`, `src/typecheck_types.h`, `src/typecheck_windows.h`, `src/ast.h`; success dominance, permission/root tracking, temporary capture, header/tail certificates, nested reborrow suspension, direct-call effects, joins/loops and escape prohibitions. | Large, 6–10 days |
| 4. C lowering | New `src/codegen_windows.h` plus `src/codegen.h`, `src/codegen_nodes.h`, `src/codegen_values.h`, `src/codegen_types.h`, `src/codegen_calls.h`, `src/codegen_stmts.h`; one guard, pointer handle, optional tail, unchecked byte operations, call ABI. Update `src/optimize.h` and `src/bce.h` traversals/effect handling, not the proof policy. Reuse float helpers in `src/runtime/runtime.h`/`src/runtime_inline.h`; add none unless needed. | Medium, 3–5 days |
| 5. Acceptance and regressions | New `test/window_views.py`, `test/typing/window_views.goose`, `test/codegen/window_views.goose`, `test/lifetimes/window_views.goose`, negative fixtures in `test/errors_tc/`, parse negatives in `test/errors/`, outputs in `test/expected/`; integrate with `test/run_tests.py` and CMake test registration in `CMakeLists.txt`. | Medium/large, 4–6 days |
| 6. Documentation and editor | `docs/reference.md`, `docs/compiler-definitions.md`, `docs/stdlib.md`, this design, new `samples/window_views.goose`; `src/lsp.h`, `src/lsp_analysis.h`, `src/lsp_features.h` for field definition/hover/completion and creation scope. Document binary-reader coexistence, not a replacement API. | Small/medium, 2–3 days |

Total: **20–33 engineering days**, roughly 4–7 working weeks, before a
production adoption/performance campaign. Packed-word integration is a
separate **2–4 day** increment after that design is implemented. It touches
window kind checking, load/store lowering, compound lvalue handling and tests;
it does not merge the designs. A later shared-memory adapter needs its own
review and estimate.

Suggested internal milestones: declarations/layout diagnostics; read-only
scoped access; mutable access with alias checks; nested/tail operations; full
acceptance. These are development milestones, not permission to ship a partial
v1 while claiming its full contract.

## 10. Test and evidence plan

Run with the fork's `goose++` driver. Follow `test/const_if.py`'s pattern of
fresh processes, emitted-C inspection, and alternating build definitions.
Use temporary directories for generated C/binaries and clean them on success
and failure. These are proposed implementation tests, not tests this design-only
commit claims to have run.

### 10.1 Creation, validity, and evaluation

For N=42, test length 0, 1, 41, 42, 43, and a larger buffer. For each, include
positions -1, 0, `len-N-1`, `len-N`, `len-N+1`, `len`, `len+1` where
representable, plus `INT64_MIN` and `INT64_MAX`. At length 42, position 0
succeeds and position 1 fails; at length 43, position 1 succeeds and 2 fails.
At `len-N`, success yields an empty tail. Negative lengths cannot be forged
through the safe API. Do not construct fake huge slices to test arithmetic;
use valid short buffers with extreme positions, plus compile-time extent-limit
tests. Failure must return a marker through `else`, never abort or read memory.

Use side-effect counters to show source and position are evaluated once in
source order, no success body runs on failure, and no cursor is advanced.
Test zero/negative/out-of-range declaration lengths and constant-expression
overflow separately. Put a one-byte-short record beside a protected page in a
native test to detect speculative source loads introduced incorrectly by the
compiler. Compare behavior at O0 and optimized settings.

### 10.2 Fields, order, nesting, and writes

* Test every signed/unsigned width with zero, extrema, high-bit patterns and
  misaligned positions, both orders and per-field overrides. Use byte-exact
  expected results, not only roundtrips which could hide matching bugs.
* Test f32/f64 positive/negative zero, finite values, infinities, subnormals,
  and NaN payloads via bit inspection. Plain field roundtrips must retain bits.
* Test fixed byte fields, fixed-array assignment, static and dynamic indexing;
  a bad dynamic index must still fail by ordinary slice rules. Reject slice
  assignment of unknown length, unsupported fields and scalar address-taking.
* Seed neighbors and reserved gaps with sentinel bytes, write each scalar and
  byte range, and compare the complete buffer. Test compound assignments for
  one evaluation of each operand. Nested assignment changes only child bytes.
* Exercise multiple nesting levels, exact-end nested fields, cycles, overlaps,
  duplicate names, valid constant sub-windows and compile-time rejection one
  byte beyond the parent. Dynamic child construction fails recoverably and
  contains exactly its own range guard.
* Exercise mutable header plus mutable tail, empty tail, prefix preservation,
  byte-range-to-child reborrows and nested lifetime endings. Lengths read from
  fields must still be validated before use on the tail.
* Alternate `--define DEBUG=true/false` in fresh compilation and cache-enabled
  runs: inactive fields do not resolve or emit, offsets do not slide, selected
  N and fingerprints agree, and an active field crossing N is rejected.
* After packed-word integration, verify byte order then bit extraction, bit
  update preserving all other bits/neighbor bytes, and rejection of backing
  representations requiring unchecked validity assumptions.

### 10.3 Lifetime and alias rejection

Positive cases include simultaneous read-only views, copied scalar results,
disjoint named mutable children and the certified header/tail split, direct
helper calls, and all structured early exits. Negative cases include reads
through an original alias while a mutable view exists, writes under a read-only
view, mutation via a second alias/callee/global, source growth/shrink/free/refill,
source invalidation during position evaluation, return/store/capture of the
handle or field slice, indirect/extern calls accepting views, worker transfer,
permission upgrades, and parent use during a conflicting child borrow.
Test branches, loops, recursion, rebinding, and `return ... from`; proof and
root information must survive cloning and specialization. Diagnostics should
identify the borrow site and conflicting operation. Failure branches must
release temporary loans before running fallback code.

### 10.4 No hidden field checks

Compile a fixture taking runtime `data` and `at`, with one creation and several
field reads/writes, at O0 and O2 using GCC and Clang. Extract the relevant
function bodies from emitted C rather than grepping the entire runtime. Assert:

1. One logical range predicate dominates creation; no field operation contains
   `GS_IDX`, `GS_E_SLICE`, `gs_idxfail`, `binary::range_ok`, or another guard.
2. Helpers called by field lowering contain no hidden extent/validity guard.
   Direct Goose helper functions receiving window parameters also contain none.
3. Nested projections and constant sub-windows add zero guards; dynamic child
   creation adds one. Scalar field writes emit only their width's bytes.
4. An unrelated dynamic index in the same fixture still has its normal guard.
   Do not use a global "disable bounds checks" option to satisfy this test.
5. Generated C contains no unaligned typed dereference or runtime endian
   selection. Optimized disassembly records the actual load/store/swap shape;
   O0 proves the no-check contract independently of C optimization.

Run relevant existing BCE, slice lifetime, const-if, binary stdlib and codegen
suites. Add sanitizer executions for native generated C where supported.
TinyCC smoke tests verify pure-buffer behavior; other architectures require
actual cross-target validation before claiming endian/alignment portability.

For performance, compare a local `binary::read_*` implementation, the new view,
and Slipstream's existing typed/copy path on the same fixed-record workload.
Measure runtime, code size and compile time, then end-to-end validator/decoder
behavior if adopted. Do not infer speed gains from source check counts: BCE
may already remove some, and native record-copy access may already be cheap.

## 11. Risks and recommendation

The largest risk is borrowing: today's lifetime and shrink analysis must be
extended to enforce scoped read/write conflicts through aliases and direct
calls. A false acceptance could leave an unchecked dangling pointer; conservative
rejection is preferable. The constrained v1 handle surface makes the proof
reviewable but may reject convenient APIs. Budget a dedicated audit of that
phase before claiming mutable views are safe.

Other risks are metadata loss during AST cloning; stale layout caches across
build definitions; integer overflow during layout or record-position arithmetic;
incorrect signed/float bit conversions; unsafe C alias/alignment shortcuts;
code-size growth from O0 byte assembly; and confusing native packed structs
with portable wire layouts. Caller arithmetic such as `base + index * 42`
remains the caller's checked computation: a successful window does not prove
that a wrapped position was the intended record. Streaming refill and native
worker publication are separate lifetime constraints, not erased by this API.

Recommend the named explicit layout, mandatory endian default plus scalar
overrides, existing constant-expression subset, configuration-only conditional
fields with stable explicit offsets, scoped failure binding, conservative
borrow rules, certified nested/split projections, and the field-kind table in
section 2. Keep packed-word support as a specified later integration. The
result is a small wire-layout language with a substantial but explicit checker
obligation; it should ship only when emitted-code and lifetime tests prove
both halves of the contract.

## 12. Validation of this design-only change

The compiler/library and Slipstream sources listed above were inspected at the
pinned revisions. Record widths and offsets were checked against the paired
Goose/C declarations and native size assertions. The document was checked for
whitespace errors with `git diff --check`. No compiler changes, builds, runtime
tests, performance measurements, or Slipstream changes were made. No build
artifacts were created. Implementation and performance results remain future
work as explicitly described in sections 9–10.
