# Native pages and locality implementation

## Existing architecture

`runtime_threads.h` owns shared memory through a slab registry. Each owner
stores the original base and byte length. Shared views store subranges.
Ordinary access is serialized through the registry mutex, while atomic
operations validate stable descriptors and use native atomics. Worker loans
pin the allocation until teardown. `runtime_os.h` implements read-only file
mappings and byte-range page advice. Those mappings and ordinary byte
allocations keep their existing ownership rules.

The compiler typechecks to concrete `FnSpec` bodies. The optimizer counts
calls across the application and uses those counts for inlining. BCE can
seed a specialization with facts proved by its callers. The C generator
ordinarily names overloads with specialization IDs, emits types and helper
tables on demand, and puts per-instance globals in `gs_globals_t`. A worker's
`GS_GL` points at its own instance. Finally, the build driver compiles the C
alongside the cached runtime and the program's native packages.

This checkout has no `MergeSpecs` pass by that name. Typechecker
specialization reuse remains, and can produce distinct specializations for
the same apparent signature when borrowing facts differ. Placement uses
stable concrete type keys and rejects ambiguous keys that would otherwise
produce the same native symbol. GNU C identical-code folding is disabled
for group units. Group members and required helpers have independent
sections and linker relaxation is disabled for the final locality link.

## Implementation stages and affected components

1. Extend `src/runtime/runtime.h` and `runtime_threads.h` with permission
   records and pin checks under the existing registry lock. Read system page
   size, check arithmetic before mapping, and hold the original reservation
   through successful release. Keep one byte of permission state per page.
2. Add `page_*` in `builtins.h`, `typecheck_builtins.h`, and
   `codegen_builtins.h`. In `stdlib/memory.goose`, use a private pin, reference
   provenance and `defer` to provide indexed slices with ordinary bounds
   elimination. `codegen_values.h` includes a defer fix for branch exits from
   inlined bodies. Publish executable pages only after writes are complete
   and cache synchronization and final permissions succeed.
3. Record declarations in `ast.h` and `parser.h`, preserve them through
   `dump.h`, and validate group inputs in `locality.h`. Use dependencies from
   checked call nodes, generic specializations, format and dispatch calls,
   and global references. Current function values are compile-time entities.
   Captured function-value specializations and nonlocal returns across the
   group ABI are rejected.
4. Add group-aware inlining and BCE boundaries in `optimize.h`,
   `optimize_basecase.h`, and `bce.h`. Use a fresh C generator in
   `codegen.h`, `codegen_frames.h`, and `codegen_emit.h` for each group.
   Disable caller-derived group facts and retain the host's ordinary
   optimizer. Group bodies cannot use private program stack or TLS state.
   An explicit context argument carries instance-specific state at native
   call speed.
5. In `locality_native.h` and `main.cpp`, compile one native object per
   group. Retain sections reachable from the member symbols, including
   native compiler-created tables and static helpers. Read ELF symbols,
   sections, and relocations to validate imports and compute placement.
   Generate the same plan for both modes and verify the linked ELF in
   static mode. Section offsets and normalized hashes come from the object
   and linked executable checks.
6. For mapped mode, emit binary section chunks, symbols, permission ranges,
   relocations, and link-resolved import addresses into a generated
   descriptor object. The runtime loads it through the page API. Both
   modes embed a relative manifest and build a JSON manifest beside the
   executable. The loader checks every relocation write and the x86-64
   signed displacement. Native invocation happens through application
   ABI adapters or initialized direct-call-site pointers in the host.
7. Run `test/native_locality.py` with GCC and Clang. Exercise the API and
   injected OS failures, compare complete normalized manifests across
   unrelated edits at Goose O0 and O2, and compare runtime bytes against
   the recorded section hashes. This test also runs in the baseline suite.

A page transition that fails after a partial OS change marks the complete
affected interval unavailable to safe borrows. A retry through decommit
revokes access and discards contents before the interval becomes eligible
for commit again. Loader failure releases its pin and closes the original
mapping. The page API tests inject reservation, descriptor allocation,
protection, discard, and release failures.

## Stability and optimization

Group emission order follows stable symbols, with default placement
independently sorted by protection and section name. The host cannot change
group inlining thresholds or supply bounds assumptions. Native compilation
still optimizes the group as one unit. Group runtime diagnostics use file
names and declaration-relative line numbers so moving an unrelated
declaration does not alter the payload. Explicit source introspection such
as `src_line()` retains its semantics and supplies a group input.

The stability contract covers identical group sources and concrete
specializations, dependency declarations and their ABIs, compiler and
target settings, and placement configuration. Introducing another concrete
specialization changes the group inputs. Source analysis checks direct
dependencies and the object check catches additional imports, unsupported
relocation kinds, TLS and mixed writable/executable sections. Static
placement verifies the final normalized bytes as well as the symbol and
segment layout. External addresses in a mapped image are resolved at
build/link time through descriptor pointers and installed just once.
The descriptor's payload is file-backed before loading and the mapped
executable copy is anonymous. Static mode has one executable copy.

## Current limits

- The initial backend targets x86-64 SysV ELF on native Linux. Shared
  libraries, TinyCC, raw generated-C builds, integrated benchmark mode,
  cross-target page configurations, and non-ELF formats are follow-up work.
  Native debug builds keep Goose's debug checks and omit group DWARF.
- Mapping handles internal x86-64 PC32, PLT32, and 64-bit absolute relocations,
  and external PLT32 function branches and explicit absolute imports.
  Dynamic externs, GOT/TLS relocations, unwind tables, weak optional
  imports, and native modules that depend on host-only inline headers
  require additional support. Group object import declarations identify
  native ELF symbols. Use an explicit context for ordinary Goose globals.
- Mapped entry addresses expose the generated specialization ABI. An
  application that calls through an address must use a matching adapter
  and target features. Arbitrary native code can escape the language's
  memory-safety rules.
- A group's live specialization set, type representations and native import
  ABIs are part of its inputs. Closely related but differently borrowed
  specializations with coincident keys are diagnosed. An uninstantiated
  generic supplies no concrete native member.
- The page bitmap costs one byte per reserved page. ELF placement supports
  one contiguous image smaller than 2 GiB. Adjacent protection ranges may
  occupy page-rounded spans even for small payloads. Imported branch stubs
  cost 16 bytes each, plus relocation and import records.
- Runtime inspection gives relative placements and actual base addresses
  where available. The static link address is the linker's virtual address
  before ASLR. Bundled mapped payload bytes may contribute to peak RSS
  while they are copied.
- Slipstream's current SIMD implementation has dependencies on Goose
  helpers in other files, including floating-point and runtime code. Its
  actual helper chain and its performance suite still require a dedicated
  integration and matched benchmark run.

The [performance and memory measurements](native_locality_measurements.md) cover a synthetic
kernel and direct residency measurements for a native page reservation.

## Automatic order as follow-up

The explicit planner accepts a stable ordering key per member. An automatic
ordering pass can propose those keys before placement while treating fixed
offsets, residues, page boundaries, and padding as hard constraints.
`Optimizer::ReachTree` and `CodeGen::CollectSpecs` already discover call edges.
A low-cost static estimate can count call sites and weight ones inside
loops above sites on cold branches. Native object symbol sizes and relocation
sites provide the resulting instruction footprint and some call-site
offsets. These are estimates. Profile-guided placement could substitute
measured execution and edge counts and use samples for hot/cold blocks and
global accesses. Ordering candidates should use stable symbol keys to break
ties, preserve explicit placement, and report the measured or estimated
inputs. This revision uses the explicit order and deterministic defaults.

References for the native layer include Linux page protection behavior,
x86-64 relocation definitions, GNU ld section addresses, and GCC's
interprocedural optimizer. [Linux mprotect](https://man7.org/linux/man-pages/man2/mprotect.2.html)
[x86-64 psABI](https://gitlab.com/x86-psABIs/x86-64-ABI)
[GNU ld](https://sourceware.org/binutils/docs/ld/Output-Section-Address.html)
[GCC optimization options](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html)
