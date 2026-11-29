# Native memory

Native memory is separate from Goose arrays, references and copied worker
globals. `SharedOwner`, `SharedView`, `SharedAccess`, `SharedAtomicU32`,
`SharedAtomicU64` and `SharedPointer<T>` are opaque compiler types. Safe Goose cannot construct their
fields, convert integers to them, serialize them, or use them in C signatures.
Queues reject capabilities except for the direct `SharedPointer<T>` transfer
described below. Copying a capability copies its authority; it does not create
a second allocation or a second right to free storage.

The concurrency types `Thread<T>` and `Channel<T>` are opaque runtime tokens,
not native-memory capabilities. They expose no address, borrow, atomic or raw
pointer conversion and do not weaken the shared-nothing rules below.

## Allocate, borrow and close

```goose
let owner, ok = shared_alloc(4096);
assert(ok);
let view = shared_view(owner, 0, 4096);
let access = shared_borrow(view);
memory_write<u32>(access, 1, 1234, false);
assert(memory_read<u32>(access, 1, false) == 1234);
shared_release(access);
assert(shared_close(owner));
```

`shared_alloc(bytes)` returns an owner and a success flag. Zero size, sizes
outside the native address space and OS allocation failures return false and
an invalid owner. POSIX uses anonymous `mmap`; Windows uses `VirtualAlloc`.
The runtime never fills or eagerly touches the allocated byte range. OS demand
paging supplies initial zero bytes; physical-memory exhaustion on later page
fault follows the operating system's policy.

`shared_view(owner, offset, bytes)` checks the complete subrange.
`shared_size(owner|view|access)` reports its byte length as `u64`. No operation
uses unchecked `offset + size` arithmetic. A zero-length view is valid at the
end of an allocation.

Every ordinary load, store and copy requires a live `SharedAccess` returned by
`shared_borrow(view)`. A borrow authorizes the calling thread exclusively for
that byte range. Creating any overlapping borrow fails, including a second
borrow on the same thread. Disjoint ranges may be borrowed independently.
`shared_release(access)` ends the authorization and invalidates all copies of
that access capability. It is an error to read, write or release it afterward.
Release before waiting for another worker that needs an overlapping range.

`memory_read<T>(access, offset, big_endian)` and
`memory_write<T>(access, offset, value, big_endian)` support exactly
`i8/i16/i32/i64/u8/u16/u32/u64`. `false` selects little endian and `true` selects
big endian, independently of host byte order. The runtime copies scalar bits
with `memcpy`, so unaligned byte offsets are supported. Bounds and read-only
permissions are checked in every build. `memory_copy(dst, dst_offset, src,
src_offset, bytes)` validates both authorizations and permits overlap through
`memmove`.

Only the owner thread can close an allocation. `shared_close(owner)` returns
false if it is already closed, invalid, has live worker leases, or has active
borrows; a false result leaves a live allocation open. Successful close
unmaps once and invalidates every derived capability. A slot reused by a later
allocation has a new generation, so stale values never revive.

Worker arguments may explicitly include `SharedView` and shared atomic
capabilities. Owners and active accesses cannot cross worker boundaries.
Ordinary references, arrays and worker globals retain their existing isolation
rules. Leases are acquired before native worker creation and retained through
all worker execution. Normal return and a contained abort both release
abandoned borrows, owned allocations and worker leases before completion is
published. A worker-created allocation passed to a child is reclaimed only
after the last child's lease ends. Main normal return performs the same
context cleanup. Process-fatal exits rely on OS reclamation.

Capability value wrappers have byte alignment, so packed fields, arrays,
returns and worker packets never require an aligned wrapper address. Registry
descriptors and mapped atomic cells retain their natural alignment.

Capability records occupy stable reusable metadata slabs. Mapping storage is
released on close; the slabs retain generation tombstones and grow only with
peak simultaneous descriptor usage. Routine scalar accesses allocate no heap
memory. Borrow creation, view creation and worker handoff are setup operations.

See [the shared job sample](../samples/32_shared_jobs.goose) for a complete
worker pool with indexed completion flags and disjoint result ranges.

## Typed shared pointers

`shared_pointer_alloc<T>(value)` returns `(SharedPointer<T>, SharedOwner,
bool)`. On success it copies one recursively admissible fixed-size flat value
into a new anonymous owner, with its private header in the capability registry.
Strings, slices, references, runtime-sized arrays,
function values, native capabilities and variable-mode ADTs are rejected
anywhere inside `T`, in every type context after generic substitution.
`shared_pointer_copy` returns a complete snapshot;
`shared_pointer_store` replaces it atomically with respect to other copy/store
operations. Neither exposes a Goose reference or raw address.

Assignment aliases one retained claim; it does not increment the count.
`shared_pointer_retain` creates a distinct retained handle, and
`shared_pointer_release` invalidates that handle and its aliases. Each retained
handle prevents owner close. The last release removes the object but does not
close its owner. Stale and wrong-type operations abort. Counting uses the
existing lock-free u64 substrate; supported native targets are unchanged and
TinyCC remains rejected.

A direct pointer can cross `thread_spawn`. Every argument gets a distinct
retained packet claim. A stored pointer expression is borrowed and keeps its
source claim; a temporary pointer result has its source claim consumed in the
same registry transaction that creates the packet claim. A field or index is
stored only when its entire receiver path is stored, not when rooted in a call,
literal or control-expression temporary. This applies to ordinary function
results as well as builtins. Packet claims are pending until assigned to the
child before native creation, and only that transaction is rolled back on
creation failure. A lease releases its claim only while it still owns that
exact live claim, so explicit release, queue transfer and nested transfer do
not let an earlier lease revoke the later owner. Duplicate use of one consumed
temporary is stale-handle misuse; it aborts outside runtime locks and contained
cleanup reclaims any packet claims already prepared. It can also be
the exact element type of a typed queue. Successful `qput` transfers the handle
and invalidates the sender; a full-queue failure leaves it with the sender. A
successful receive transfers it to the receiver. A poll/timed-get miss returns
an invalid zero handle with false. Shutdown releases undelivered handles. This
narrow exception does not apply to wrappers and does not make capabilities
serializable or valid in FFI.
Passing a stored handle does not consume it. Any temporary pointer result is
consumed after a distinct packet claim is retained, without special-casing
`shared_pointer_retain` syntax. A function returning an existing alias
transfers that source claim; retain before returning when another alias must
remain authoritative.

Worker-created owners with queued or otherwise retained pointer claims remain
mapped after their creating worker exits. The orphan is reclaimed after both
its worker leases and its last pointer claim end. A queue claim is marked
queue-owned on put and adopted by the receiving thread on get. Shutdown closes
admission and detaches nodes under the queue mutex, releasing claims that were
never received exactly once. It deliberately leaves the closed queue state
allocated until process teardown so detached blocked or racing workers cannot
use freed mutex, condition or queue storage; no worker join is added.

The u64 reference-count update is an always-lock-free atomic operation on the
supported targets. Descriptor creation, invalidation and reclamation still run
under the capability-registry mutex, so retain and release as complete
operations are thread-safe but not lock-free.
Pointer-only programs emit the same supported-frontend and always-lock-free
u64/generation assertions as shared atomic capabilities. There is no
`libatomic` or mutex fallback; TinyCC and unsupported native frontends remain
explicitly rejected.

`shared_pointer_alloc<T>(owner, offset, value)` registers a checked payload
range in an existing writable anonymous owner and returns `(pointer, ok)`. The
owner is creator-thread-only; the range must be in bounds and disjoint from
ordinary borrows, atomic regions and other live pointer objects. Those bytes
remain unavailable to borrows and atomic registration until the last claim is
released. The one-argument convenience form creates a fresh owner and returns
`(pointer, owner, ok)` through the same registration path.

## Atomic regions and indexed job tables

`shared_atomic_u32(owner, offset, initial)` and `shared_atomic_u64` register
one aligned atomic slot. `shared_atomic_array_u32(owner, offset, count, initial)`
and its u64 counterpart register and initialize a whole typed region, returning
a `SharedView` for that region. Workers obtain an existing slot with
`shared_atomic_view_u32(region, index)` or `shared_atomic_view_u64`. Derivation
checks width, generation and index inline; it allocates no metadata or heap.
This permits one worker argument to carry thousands of completion slots.

Registration rejects read-only storage, out-of-bounds or unaligned ranges,
any overlapping ordinary borrow, and any previously registered atomic bytes.
Atomic ranges remain permanently unavailable to ordinary borrows until close,
even when the atomic capability is no longer used. U32 and u64 regions cannot
partially overlap. Native atomics use host integer representation; endian
scalar conversion does not apply to an atomic range.

`atomic_load(a, order)`, `atomic_store(a, value, order)`,
`atomic_exchange(a, value, order)`, and
`atomic_fetch_add/sub/and/or/xor(a, value, order)` use exactly the handle's
unsigned width. Fetch operations return the old value and arithmetic wraps at
that width. `atomic_compare_exchange(a, expected, desired, success, failure)`
returns `(observed, exchanged)`: on failure, observed is the actual old value.
CAS is strong, with no spurious failures.

Orders are compile-time string literals or named global string constants:
`"Relaxed"`, `"Acquire"`, `"Release"`, `"AcqRel"`, `"SeqCst"`.
Loads reject Release/AcqRel, stores reject Acquire/AcqRel, and CAS failure orders
must be load orders no stronger than success. Every invalid combination is a
compiler error. `atomic_is_lock_free(a)` explicitly reports the supported width.
The complete atomic path requires both an always-lock-free native GCC/Clang
cell width and always-lock-free 64-bit generation validation, even for u32
cells. Descriptor records have explicit eight-byte alignment and slab stride.
A u32-only target without that generation capability is rejected;
TinyCC/JIT is rejected before execution because its in-memory backend lacks
TLS support; generated C also gives explicit capability errors for unsupported
frontends, including MSVC. There
is no mutex fallback disguised as lock-free behavior.

Routine atomic operations consist of inline generation/kind/alignment/bounds
checks followed directly by a GCC/Clang atomic builtin with a constant order.
They take no central mutex, call no ordinary application helper and allocate
nothing. The owner thread alone may close, and every worker's allocation lease
prevents close/unmap until worker cleanup. Descriptor generations are published
atomically and stable slabs keep stale handles safe to reject. This lifetime
protocol pins storage through the actual atomic instruction, rather than
merely validating a token before an unprotected access.

## Readonly files, byte buffers and page advice

`shared_map_readonly(path, bytes)` returns `(SharedOwner, bool)`. The size is
explicit, positive and no larger than the file; missing files and OS mapping
failures return false. It uses a readonly file mapping and closes the file and
mapping handles after the view is established. `shared_close` later unmaps the
view. Mapping a file does not snapshot it: external changes can become visible.
The application must keep other actors from truncating a mapped file. External
truncation may cause an OS mapping fault (for example SIGBUS); it is outside
contained Goose abort recovery.

A readonly mapping permits overlapping read borrows across workers. Every
write and atomic registration is refused. `shared_view(view, offset, bytes)`
creates a checked subview, including in workers. A subview preserves readonly
permissions and typed atomic regions; an atomic subview must contain complete,
aligned slots. Views are setup metadata retained until allocation close.

For repeated jobs, use `shared_borrow(view, offset, bytes)` directly. It checks
the requested byte range and creates a reusable access record. Releasing it
reuses that record, so metadata remains bounded by concurrent borrows rather
than job count. The one-argument spelling borrows the entire view.

`memory_read_bytes(access, offset, out)` copies into an existing writable
`u8[:]` buffer; literals, const slices and serialization byte views cannot be
its destination. `memory_write_bytes(access, offset, bytes)` copies from a
read-only byte slice. The buffer length determines the checked byte count.
Neither exposes a Goose reference into shared storage.

`shared_page_advice(view, offset, bytes, advice)` returns `(supported, applied)`.
Advice is a compile-time `"Normal"`, `"Sequential"`, `"Random"`, `"WillNeed"`,
or `"DontNeed"`. POSIX uses the available `madvise` capability; Windows currently
reports unsupported. A supported OS request may fail and reports applied=false.
Advice may cover pages surrounding the byte range. DontNeed is permitted only
for readonly mappings: it is always refused for anonymous live data because
those OS semantics could erase bytes. Advice grants no memory-access rights.

Native type names are reserved at the root for type declarations. A namespaced
user type and a generic parameter can use the same leaf name with normal
lexical priority. `::SharedView` unambiguously names the native type, and type
dumps retain that qualification.

## Explicitly unsafe C pointer interoperability

`UnsafePtr` is an opaque raw object pointer, separate from every safe shared
capability. These operations are **not memory-safe**. Their names mark the
unsafe boundary; Goose does not add an `unsafe` block or infer pointer access
from an integer.

The root type name `UnsafePtr` is reserved, like the safe native type names.
Namespaced user types and bound generic parameters keep their normal lexical
priority; `::UnsafePtr` explicitly names the root native type.

| Intrinsic | Result |
| --- | --- |
| `unsafe_ptr_from_handle(handle: u64)` | `UnsafePtr`, after an address-width check; zero is null |
| `unsafe_handle_from_ptr(pointer: UnsafePtr)` | `u64`, zero for null |
| `unsafe_ptr_add(pointer: UnsafePtr, byte_offset: i64)` | `UnsafePtr`, after checked signed address arithmetic |
| `unsafe_load<T>(pointer: UnsafePtr, big_endian: bool)` | `T` |
| `unsafe_store<T>(pointer: UnsafePtr, value: T, big_endian: bool)` | No result |

`T` is exactly `i8/i16/i32/i64/u8/u16/u32/u64`. `false` means little endian;
`true` means big endian, independently of the host. Loads and stores copy the
scalar bytes with `memcpy` and assemble/disassemble their bits. Packed,
unaligned scalar storage is supported; no typed, potentially unaligned C
lvalue is dereferenced. These operations are ordinary non-atomic copies and
are unsuitable for volatile device memory or concurrent atomic storage.

The caller must guarantee all of the following for each raw access:

- The pointer has valid provenance from a live C allocation or object, and
  the complete scalar byte range belongs to that object. An integer address
  alone does not establish provenance or make storage valid.
- The object remains alive throughout the access; stores have permission to
  write every byte. Retaining a pointer or a handle does not retain its object.
- Object representation, aliasing/effective-type rules and synchronization
  permit the byte access. Unaligned copies remove the scalar alignment
  requirement only; they do not remove the object's own alignment or C ABI
  requirements, data races, borrow conflicts, or lifetime obligations.
- Pointer arithmetic remains within the same live object (or one past it,
  without dereferencing there). A numerical overflow check cannot prove this.
  The computed integer address must convert back to the intended object
  pointer on the target C implementation. No provenance is fabricated by
  arithmetic or by a handle conversion.

Null loads, stores and additions abort, including adding zero to null.
Loads/stores check numerical overflow of the complete scalar address range;
addition checks underflow and overflow even for `i64.min`. Checks apply in
release and debug builds. They cannot detect dangling pointers, unmapped
addresses, object bounds violations, readonly memory, alias violations, or
races. Violating the caller obligations can crash or cause undefined behavior.
Converting null to/from handle zero is allowed. There is no implicit default
constructor for `UnsafePtr`; use the explicit conversion to create null.

The native ABI is C `void *`. A direct extern may accept or return `UnsafePtr`
for an object-pointer parameter or result; the whole extern call is an unsafe
C boundary. For example, tests declare libc `malloc`/`free` directly. Match
all parameters, results, calling conventions, alignment and ownership rules
against the real C signature. Function pointers and capability pointers are
not supported. Existing externs returning opaque `u64` object addresses may
be adapted explicitly with `unsafe_ptr_from_handle`; merely calling a
returned integer a handle provides no validity guarantee.

The current C backend lays out pointers in eight bytes. Generated code checks
`UINTPTR_MAX == UINT64_MAX` and the sizes of `void *` and `uintptr_t`, and
rejects other targets explicitly instead of narrowing addresses or silently
changing packed layouts. This requires the target's conventional flat-address
object-pointer/integer roundtrip ABI. Address conversion never truncates.
GCC and Clang lower the alignment of the pointer typedef to one byte, while
retaining the C `void *` scalar ABI. This supports pointers stored after
four-byte array headers and in packed fields, including references, copies
and returns. It does not lower foreign objects' own C alignment requirements.
TinyCC ignores the required typedef alignment reduction and is explicitly
rejected for `UnsafePtr`; other frontends without this extension are rejected
too. Ordinary packed layouts gain no padding, and alignment sanitizers remain
enabled.

Safe owners, views, accesses and atomic capabilities cannot convert to or from
raw pointers, handles, integer casts, byte images or extern signatures. The
unsafe intrinsics do not expose shared mappings or bypass their registry.
`UnsafePtr` also cannot use numeric casts, serialization, queues, worker
arguments (including nested values), or worker globals. A programmer who
explicitly sends a numeric handle and reconstructs a pointer inside a worker
has created another unsafe boundary and must arrange lifetime, ownership,
permissions and synchronization themselves. There is no implicit handoff or
lease for raw C objects, and no general garbage collector.

The scalar copies and address arithmetic are emitted as compiler intrinsics,
with no heap allocations, registry calls or application helpers on the hot
path. Run `python3 test/unsafe_pointer.py --exe build/goose` for the dedicated
GCC/Clang, debug/release and ASan/UBSan matrix (alignment checking enabled).

A valid raw store may target an ordinary writable Goose scalar whose address
was exposed to C. The compiler treats `unsafe_store` as an unknown write for
bounds analysis, including through non-inlined wrappers. It invalidates facts
about reachable storage instead of retaining bounds established before the
write. C extern calls have the same conservative effect: a call can use a raw
pointer or a reference retained by an earlier call even when its current
signature has no reference argument. Previously evaluated operands keep their
snapshotted values; later reads observe the write. The alias regressions in
`test/unsafe_pointer_alias.py` exercise these cases as part of the matrix.
Native atomic operations, worker spawn/wait and queue synchronization also
invalidate reachable facts:
an explicitly transferred numeric handle can let a worker reconstruct a raw
alias, write it, and publish that write before an ordinary read in its owner.
This still requires the caller to guarantee object lifetime and synchronize
every access; no raw pointer or capability is implicitly transferred.

The pre-existing `stdlib/ffi.goose` `cstr` and `bytes` helpers still accept
opaque `u64` addresses and trust C pointer/length validity. They copy results
but cannot validate provenance, termination, lifetime or accessible bounds;
their older names do not make those raw operations memory-safe. The explicit
pointer API does not change or weaken safe shared-memory operations.

## Auditing worker FFI

The optional [strict worker-native contract](worker_native_contract.md) rejects
unclassified or main-thread-only externs, and unsafe pointer builtins, reached
from worker call graphs. It complements the existing shared capabilities;
annotations do not prove synchronization or lifetime rules for native handles.

## Fork-only unsafe raw address atomics

The owner authorized this deliberate unsafe facility for the jtenner fork on
2026-10-30, overriding the scope study's recommendation to require capabilities.
It is fork-only and must not be proposed upstream. Existing `SharedAtomicU32`
and `SharedAtomicU64` contracts are unchanged.

Each builtin requires exactly one type argument, `u32` or `u64`. Addresses are
`u64` integer address values, as returned by `unsafe_handle_from_ptr`:

| Builtin | Result |
| --- | --- |
| `unsafe_atomic_is_lock_free<T>()` | `bool`, for the selected width |
| `unsafe_atomic_load<T>(address, order)` | `T` |
| `unsafe_atomic_store<T>(address, value, order)` | no result |
| `unsafe_atomic_fetch_add<T>(address, value, order)` | previous `T`, wrapping addition |
| `unsafe_atomic_fetch_sub<T>(address, value, order)` | previous `T`, wrapping subtraction |
| `unsafe_atomic_exchange<T>(address, value, order)` | previous `T` |
| `unsafe_atomic_fetch_and<T>(address, value, order)` | previous `T` |
| `unsafe_atomic_fetch_or<T>(address, value, order)` | previous `T` |
| `unsafe_atomic_fetch_xor<T>(address, value, order)` | previous `T` |
| `unsafe_atomic_compare_exchange<T>(address, expected, desired, success_order, failure_order)` | observed `T`, success `bool` |

Compare-exchange is strong (no spurious failure). On success the observed value
is the original expected value; on failure it is the actual value of the cell.
Orders use the existing compile-time strings `Relaxed`, `Acquire`, `Release`,
`AcqRel`, and `SeqCst`, with the same load, store and failure-order restrictions
as capability atomics. Load rejects Release/AcqRel, store rejects Acquire/AcqRel;
all read-modify-write operations accept all five orders. CAS failure rejects
Release/AcqRel and orders stronger than the success order. Exchange and every
fetch operation return the value that preceded the update; addition and
subtraction wrap at the selected width.

**The caller owns the address, its alignment, its lifetime, and the rule that
the cell is touched only through these operations.** The caller must provide
valid provenance, sufficient allocated extent, read/write permissions and
synchronization; retain the allocation until every worker has joined. There
is no capability registration, ownership tracking, bounds checking or lifetime
validation. Null, out-of-target-width and misaligned addresses abort with a
source diagnostic before dereferencing; alignment is 4 bytes for u32 and 8 for
u64. These checks cannot make an otherwise invalid address safe. Do not mix
ordinary accesses, unsafe_load/store, or capability accesses with these cells.

Only native GCC/Clang targets where the requested width is always lock-free
are accepted. TinyCC and MSVC are explicitly rejected, with no mutex fallback.
Only Linux x86-64 has been execution-verified. The opt-in strict worker-native
contract rejects these unsafe operations in worker call graphs, as it does
other unsafe native operations.

A Slipstream consumer can retain a native allocation containing an aligned
u64 counter, pass its integer address to workers, initialize it with
`unsafe_atomic_store<u64>(address, 0, "Relaxed")` before spawn, and claim work
with `unsafe_atomic_fetch_add<u64>(address, 1, "Relaxed")`. A returned index
below the job count belongs to that worker; higher indices terminate its loop.
Choose a width and workload that cannot wrap, publish job metadata before
spawn, and join all workers before reading results or freeing the allocation.
Relaxed claims distribute indices; publication of other data needs its own
synchronization. No Slipstream source changes are required by this compiler API.


## Packed words and atomic capabilities

A packed word backed by u32 or u64 converts freely to that backing for the
existing atomic load/store/exchange/CAS APIs. A concurrent field update uses
a CAS loop: load the raw integer, cast to the word, modify a local field,
cast back, and retry if compare-exchange fails. Each retry must start from the
newly loaded word so concurrent disjoint-field updates are preserved. Choose
memory orders for the surrounding protocol as usual.

Ordinary `word.field = value` is a non-atomic whole-word update; it neither
registers atomic storage nor grants shared-memory authority. Capability
alignment, lifetime, overlap and borrow exclusions remain unchanged. Workers
may receive plain packed-word copies or existing atomic capabilities. u128
backings and general u128 scalars are deferred; memory_read/write, unsafe scalar
loads/stores and atomic APIs retain their documented 8/16/32/64-bit limits.

## Owned native pages

The native page API uses the same `SharedOwner`, `SharedView`, and
`SharedAccess` registry as shared byte allocations. Native Linux builds
support page mappings. The execution tests use Linux x86-64 with GCC and
Clang. `page_size()` reports the operating system's base protection page
size in bytes.

| Intrinsic | Units and result |
| --- | --- |
| `page_allocate(page_count: u64)` | `(SharedOwner, bool)`. Maps read/write pages with initially zero contents. |
| `page_reserve(page_count: u64)` | `(SharedOwner, bool)`. Reserves inaccessible address space. |
| `page_commit(owner, first_page: u64, page_count: u64, permission)` | `bool`. Makes reserved pages readable or writable. Linux can defer supplying physical memory until first access. |
| `page_protect(owner, first_page: u64, page_count: u64, permission)` | `bool`. Changes permissions between read-only and read/write on committed data pages. |
| `page_decommit(owner, first_page: u64, page_count: u64)` | `bool`. Revokes access and discards contents. A later commit sees zeroes. |
| `page_publish(owner, first_page: u64, page_count: u64)` | `bool`. Synchronizes the instruction cache and seals writable pages read/execute. |
| `page_borrow<T>(owner, byte_offset: u64, element_count: u64, permission)` | `(SharedAccess, bool)`. Acquires a typed data pin. |
| `page_exec_lease(owner, byte_offset: u64, byte_count: u64)` | `(SharedAccess, bool)`. Acquires an executable pin over published bytes. |
| `shared_size(owner)` | `u64`, the original mapping length in bytes. |
| `shared_close(owner)` | `bool`. Releases the original complete mapping. |
| `unsafe_page_address(owner_or_exec_lease, byte_offset: u64)` | `u64`. Obtains a process address relative to the owner or executable lease. |

`permission` is a compile-time string, `"ReadOnly"` or `"ReadWrite"`.
A writable data pin excludes overlapping pins. Read-only data pins permit
overlapping readers. Permission changes and decommitment refuse any
overlapping pin. Close also refuses live worker leases and data or executable
pins anywhere in the mapping. `shared_release` consumes the authorization
for an individual pin. Capability copies share that authorization.

Page indexes and counts are independent of CPU cache lines. Page counts must
be positive and ranges must fit the original reservation. Typed offsets are
byte offsets and must be aligned for `T`. The element types are
`i8/i16/i32/i64/u8/u16/u32/u64`, and typed views use native byte order.
Acquisition, transition, and close failures return false. A failed acquisition
returns an invalid capability or skips the callback. A raw address query with
an invalid capability, stale lease, or out-of-range offset raises a Goose
runtime error. If the OS reports a transition failure, a successful decommit
can recover the affected pages. The runtime withholds data and executable pins
for those pages until recovery.

Use `import memory;` and the scoped typed-view functions for indexed access.

<!-- check-only -->
```goose
import memory;

fn main() {
    let pages, ok = page_reserve(2);
    assert(ok);
    defer assert(shared_close(pages));

    assert(page_commit(pages, 0, 1, "ReadWrite"));
    assert(memory::with_write_view<u64>(pages, 0, 128) { values =>
        values[0] = 42;
        values[1] = 100;
    });
    assert(page_protect(pages, 0, 1, "ReadOnly"));
    assert(memory::with_read_view<u64>(pages, 0, 128) { values =>
        assert(values[0] + values[1] == 142);
    });
    assert(page_decommit(pages, 0, 1));
}
```

The callback receives a Goose slice. The checker roots it in the library's
private pin, and the library releases that pin on scope exit, including a
return through the callback. Contained worker abort cleanup releases its
pins and owners. Slice indexing uses ordinary Goose bounds checks and can
use the existing bounds-check eliminator. Each access is a load or store
with no registry work. The low-level `unsafe_page_slice<T>(pin, permission)`
intrinsic requires a named typed pin. Code calling it directly must keep the
pin alive and maintain its permissions for the entire use of the slice.

Ordinary `shared_view` values can name a page mapping and can travel through
the existing worker handoff API. `shared_borrow` checks page permissions at
acquisition. A borrow covering a mixture of read-only and read/write pages
is read-only as a whole. Atomic and shared-pointer registration use ordinary
`shared_alloc` mappings.

### Executable publication

Reserve pages, commit them read/write, write the entire image and apply all
relocations, and release every overlapping data pin. Then call `page_publish`
and acquire an executable lease. Keep that lease live through all execution
of the entry point, including activation of callees in the same image.
After the last lease is released, decommit can discard published pages for
reuse. The image loader seals permissions for its entire lifetime.

Obtaining an address and invoking native code are unsafe operations. The
caller is responsible for the ABI, target features, instruction contents,
all referenced storage, and synchronization. A raw address can outlive its
capability as a number, and all uses must end before the mapping or lease
ends. Publication governs permissions and lifetime of the mapped pages.

See the [native page example](../samples/native_pages/main.goose) and
[locality groups](locality.md) for the compiler-produced image loader.
