# Native locality groups

A locality group is a set of Goose functions and fixed data compiled into its
own native object. In a native Linux x86-64 executable build, choose
`goose++ build --locality=static` or `goose++ build --locality=mapped`. Static
is the default. Both modes use a linked Goose runtime and a GCC or Clang
native compiler with GNU ld. An ordinary file can contribute one member or
use its own file default.

## Declarations

<!-- fragment -->
```goose
locality("lanes");

const counts: u64[4] = [2, 4, 6, 8];
fn lane(i: u64) -> u64 { counts[i] }
locality_member("") fn ordinary() -> u64 { 7 }
```

A file default applies to subsequent top-level native functions and global
data. Place it before declarations. Imports, namespaces, types, externs and
compile-time functions keep their normal semantics. The contextual prefix
`locality_member("lanes")` selects a group for a function or global and takes
precedence over the file default. The empty string overrides the default
with ordinary placement. Group names are 1–64 ASCII letters, digits,
underscores or hyphens. Equal group names join across files.

<!-- fragment -->
```goose
locality_config("lanes", 64, 4096, 12288);
locality_place("lanes", "lane", 0, 8, 16, -1);
locality_place("lanes", "counts", 0, 16, -1, 4096);
locality_slot("lanes", 128, 32);
locality_import("lanes", "gs_idxfail");
```

| Declaration | Meaning |
| --- | --- |
| `locality_config(group, cache_line_bytes, page_bytes, max_padding_bytes)` | Required once per group. The two sizes are positive powers of two. The cache-line size divides the target page size. The build verifies the operating system page size and the loader checks it again. |
| `locality_place(group, member, order, alignment, entry_residue, image_offset)` | All sizes and offsets are bytes. Alignment is a positive power of two up to one page. Entry residue is for functions and is relative to the configured line size. Use `-1` for either unspecified position. Use a qualified source name or a specialization signature from the manifest. |
| `locality_slot(group, image_offset, length)` | Reserves a positive span of image-relative padding. The span cannot overlap a placed member or another reservation. |
| `locality_import(group, native_symbol)` | Allows a named native link dependency. Direct calls to a Goose `extern fn` require a declaration, as do compiler-generated external references such as checked-index failure helpers. |

Placement runs in RX, R, RW order with a separate page range for each
present permission. Within a permission, increasing `order` places declared
members first, followed by the remaining sections in stable symbol order.
A member's requested alignment and the native section's alignment both
apply. An exact offset must satisfy the order, alignment, entry residue, and
reserved slots. Offsets and padding are image-relative, including for data.
Setting two fixed offsets provides exact separation, as in the sample's
80-byte displacement. The padding budget includes explicit gaps and page
rounding. A conflict or exceeded budget is a build error.

Placed data has one statically initialized fixed, flat value per declaration.
Immutable data has a const type. Mutable placed data belongs to the main
program's instance. For state used in workers, pass a context reference to
the group explicitly and let the host supply its normal per-worker global
or local instance. The compiler rejects workers that reach a placed mutable
global, and ordinary `GS_GL` globals retain their copy and ownership rules.

Function members use a stack-independent ABI. Explicit placement retains
each member's callable symbol, and GCC or Clang can still inline calls and
optimize code inside the group. Generic members emit their concrete
specializations with type-based symbol identities. A placement that names
several specializations requires the full signature. A directly referenced
Goose function belongs to the same group. A native import can also bind to
an ordinary Goose export through its declared C ABI. `export fn` wrappers
remain in the host, so the manifest's function address names the actual
group body with its Goose-generated calling convention.

## Images and manifests

Every successful build writes `<executable>.locality.json`. It reports the
group and target configuration, member and section offsets, sizes, page
indices, permissions, residues, reserved slots, relocations, imports,
padding, page rounding, and mapped extent. Section hashes and the image
identity exclude relocation field values. Static executables also record
the ELF link address. GNU ld's final symbol offsets, emitted bytes and load
segment permissions are checked against the object-derived plan.

`locality_manifest(group: const u8[:]) -> const u8[:]` returns the embedded
manifest for an image. An unknown name yields an empty slice. The embedded
manifest uses relative offsets. `unsafe_locality_base(group) -> u64` returns
the actual process address of a static group, or zero when no static group
matches. Combine it with the manifest offsets to inspect the in-process
layout under ASLR.

In mapped mode, normal Goose call sites use a process-lifetime instance
initialized before program globals. The loader copies the section payloads,
writes relocations, synchronizes the instruction cache, and applies final
page permissions before any entry is available. Internal calls remain
direct unless the native compiler chooses an indirect form for the source
operation. External PC-relative branches use a fixed-size in-image stub,
which can reach an arbitrary address in the host. A call from the host uses
an initialized function pointer. Relocations run once per loaded instance.

| Intrinsic | Result |
| --- | --- |
| `locality_load(group: const u8[:])` | `(SharedOwner, bool)`. A fresh image instance from a mapped build. This includes fresh mutable state. Static builds and unknown groups return false. |
| `locality_entry(owner: SharedOwner, name: const u8[:])` | `(SharedAccess, bool)`. A lease on a published function in the specific loaded image. Use its qualified name, or its full signature if overloaded. |
| `unsafe_page_address(owner_or_lease, offset: u64)` | The loaded image base at owner offset zero, or the executable entry address at lease offset zero. |
| `shared_release(lease)`, `shared_close(owner)` | End the lease and then release the explicit image. |

The page API seals the entire loaded image. A live entry lease pins the
mapping through execution, including its other code and data ranges. Native
invocation remains unsafe and requires the caller to supply the matching ABI
and keep the lease live. An explicit load is a deliberate new instance
separate from the application's default instance.

Build and run the [locality example](../samples/locality/main.goose) in both
modes.

```sh
goose++ build --locality=static -o /tmp/lane-static samples/locality/main.goose
goose++ build --locality=mapped -o /tmp/lane-mapped samples/locality/main.goose
/tmp/lane-static
/tmp/lane-mapped
```

The [implementation assessment](design/native_locality.md) describes
portability, dependency restrictions, layout stability and follow-up work.
