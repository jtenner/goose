# Goose features for Slipstream

Goose can reduce repeated extent checks, layout maintenance, and native resource handling in Slipstream. Start with narrow library and compiler additions. Keep the Wasm optimizer port behind a confirmed deployment requirement. No source code is changed.

## Ranked shortlist

Only proposal 8 depends on keeping Redline. Seven proposals remain useful if Starshine owns binary optimization. The shared file and codec work has separable input and output parts; it does not require two separate compiler projects. The Wasm optimizer port drops out. File output and LEB writing have less value in the engine-only case. FunctionFacts is engine analysis as well as optimizer input; do not classify all `facts_*` code as binary-optimizer code.

1. **`std::checked_add`, `std::checked_mul`, and `std::checked_align_up` — small; engine.** Replace repeated fallible extent arithmetic. The source has 36 explicit maximum-value guard expressions across 19 files.
2. **Compiler builtin `size_of<T>()` for fixed-size Goose types — small; engine.** Replace duplicated record widths in budget and ABI planning: 15 fact-pool cases and 13 validation-table widths.
3. **Bounded file-handle operations in `os` — medium; both.** Add `File`, `open_read`, `open_write`, `file_size`, `read_at`, `write_at`, and `close`. Preserve streaming input and positional output. There are 27 input-adapter calls in eight files and five optimizer-output calls in one file.
4. **Block-scoped `defer` — medium; engine, with optimizer use.** Restore callback state and release normally scoped resources. Six callback wrappers illustrate the need; fatal and contained-abort cleanup need separate rules.
5. **Extend `binary` with streaming, width-checked LEB and little-endian codecs — medium; both.** Consolidate codecs used by validation, native compilation, and Redline. Existing unsigned slice parsing is not a full replacement.
6. **Compiler/runtime `thread_poll` and `thread_wait_any` — medium; engine.** Replace the collector's one-supervisor-per-helper workaround. This is one implementation site, multiplied by up to seven helper supervisors per Store.
7. **Opt-in data-stack capacity, preparation, and trim accounting — large; engine.** Move stack ownership facts into Goose instead of duplicating them in native adapters. The fact pipeline has 46 `fact_prepare` calls in ten files.
8. **Goose-owned Wasm target through generated C and checked data stacks — large; binary optimizer.** Enable the parked optimizer-under-Node plan. Checked native growth alone is estimated at 10–20 engineering days; the complete first port is much larger.

## Engine-only shortlist

1. Checked extent arithmetic — small.
2. Fixed-type `size_of<T>()` — small.
3. Bounded positional file input — medium; omit the optimizer output layer.
4. Block-scoped `defer` — medium.
5. Streaming LEB and fixed-width reads — medium; omit optimizer encoding and size helpers.
6. Thread completion polling and wait-any — medium.
7. Data-stack capacity and page accounting — large.

The order is unchanged. The Wasm target is not required for Slipstream to execute Wasm: its current compiler emits native machine code. A future requirement to run the engine itself inside Wasm would be a different project.

## Scope and source identities

- Goose baseline: `54cb8342bcaaacb4382e78cfeea47a8faa526b1b`.
- Slipstream baseline: `748ebe9b45bda5bbb658b371d5c38f41e2164e83`.
- Survey date: 2026-10-26.
- Survey branch: `survey/goose-for-slipstream`.
- Slipstream is read-only evidence. Local changes to `experiment.md` and the untracked `experiment-results.md` are outside the survey.
- No `AGENTS.md` was found in the Goose worktree, main checkout, or parent paths. The supplied project rules apply. Slipstream's `AGENTS.md` requires low memory use, streaming validation, a reusable 64 KiB input buffer, compact indexes, and no file-access C library calls.

## Method

Count source occurrences at the pinned Slipstream revision. Separate helper definitions, use sites, files, and independent implementations. A repeated call is evidence of reach, not proof of repeated implementation work. Check each candidate against Goose documentation, standard library, compiler, and runtime. Separate existing features from missing features. Rank benefit per implementation cost, with risks and measurement gates. Do not infer speed gains from source counts.

The parked Wasm reports are on `feat/optimizer-wasm-build` (`docs/optimizer-wasm.md`) and `investigate/wasm-target-optimizer` (`docs/optimizer-goose-wasm.md`). Read their committed contents without switching the Slipstream checkout.

## Reading the ranking

This is a maintenance ranking, weighted by implementation cost. It is not a list of measured speed gains. **Small** means a narrow library addition or fixed-type compiler query. **Medium** means a new API or control-flow rule with several implementation and test paths. **Large** means a memory-runtime or target port. These are planning sizes, not commitments.

**Engine** includes decoding, validation, garbage collection, and the native compiler backend. **Binary optimizer** means Redline's rewriting and output pipeline. FunctionFacts remains in the engine scope: `src/instructions.goose:667` finalizes and publishes facts during validation; `:673` closes their storage. Native compilation also uses the fact, trace, and witness machinery. Removing Redline does not remove this work.

Unless a different revision is given, Slipstream references below use the pinned baseline. Goose references use the pinned Goose baseline, before the documentation commits. An occurrence means a source occurrence, not an execution count. Function families and representative sites are named so counts do not imply that every call repeats an implementation.

The counted set has **116 Goose files and 46,961 physical lines**: tracked `.goose` files under `src/`, `gc/`, `scheduler/`, and `validation/`, except `gc/test.goose` and `gc/bench.goose`. It includes engine drivers. The count script removes comments, strings, and 108 named test or test-entry functions before counting calls. These are static source counts, not a call-graph proof that every remaining path executes. Dedicated tests, native adapters, and design documents are inspected as supporting evidence, not added to the Goose call counts.

## 1. Checked extent arithmetic

**Scope: engine. Size: small. Proposed change: standard-library `std::checked_add`, `std::checked_mul`, and `std::checked_align_up`, initially for `u32` and `u64`.** Return a value and a success flag. Define the value on failure. For alignment, reject zero and non-power-of-two alignment. Keep ordinary arithmetic unchanged.

The source has **36 explicit maximum-minus or maximum-divide guard expressions on 33 lines in 19 files**. This is a lower bound: it excludes checks against variable limits, such as `facts_work_limit`, and checks against a named `max_address`. One lexical match in `redline_instructions.goose:113` constructs the signed minimum value; it is not a sizing guard and is excluded.

Examples show several distinct uses:

- `validation/validation.goose:30` proves `count * width + bytes` fits before snapshot allocation; `:35` checks page rounding.
- `src/facts_costs.goose:45`, `:85`, `:93`, `:98`, and `:174` check alignment, frame growth, and layout extents. Line 98 has two guards.
- `src/facts_effects.goose:415`, `:417`, `:441`, and `:443` check guest address and access-end arithmetic.
- `src/host.goose:74` and `src/host_paths.goose:89` check buffer multiplications. Line 89 has two guards.
- `src/host.goose:96`, `src/wasi.goose:43`, and `src/wasi_poll.goose:5` each check seconds-to-nanoseconds conversion.
- `src/reader.goose:56` checks metadata admission overhead. `src/facts_schema.goose:217` checks count-to-byte conversion.
- `gc/native.goose:211`, `:604`, and `:1020` check native range extents. `scheduler/pool.goose:9` checks the signed file-offset limit.

The other counted sites are `src/facts_emit_trace.goose:260`; `src/facts_memory_flow.goose:78` (two guards); `src/facts_objects.goose:581`; `src/facts_resources.goose:153` and `:154`; `src/jit.goose:899`; `src/jit_compiler.goose:443`; `src/module.goose:153`; and `src/wasi_files.goose:17`, `:69`, and `:75`.

**What Goose already provides.** Unsigned arithmetic wraps. Debug checks on signed arithmetic or casts are not a fallible extent API. `binary::range_ok` already checks a slice extent by subtraction (`stdlib/binary.goose:8`). Native memory APIs also check their own ranges (`docs/native_memory.md:30`). Neither calculates arbitrary fallible size expressions for the caller. There is no public `checked_add` or `checked_mul` in the inspected standard library or builtin table. Start with library code; add compiler lowering only if measurements require it.

**Benefit and downside.** Common helpers reduce repeated boundary reasoning without adding ownership or allocation. The main risk is changing a caller's failure policy: budget exhaustion, invalid guest input, and an internal error must remain distinct. Do not replace a caller's signed-offset bound with the larger unsigned bound. Do not use a saturating result where the caller needs rejection.

**Performance gate.** These paths include validation and compilation. Compare generated code and end-to-end validation/compilation against master. The helpers should allocate nothing and should preserve the current guard cost. Check zero, maximum, multiplication overflow, page rounding, and the exact failure result in release and debug builds.

## 2. Compile-time fixed-type size

**Scope: engine. Size: small. Proposed change: compiler builtin `size_of<T>()`, evaluated after specialization, for fixed-size Goose types only.** It returns the storage stride used by the compiler. It is not a query for a foreign C struct, a live allocation's capacity, or the serialized framing size.

There are **two repeated width planners**:

- `src/facts_schema.goose:242` has **15 pool cases**. Fourteen pass literal widths such as 16, 57, 76, and 84 to `fact_prepare_span`; the remaining case calls `fact_value_bytes()`.
- `fact_value_bytes()` at `src/facts_schema.goose:534` repeats the conditional layout: 48 bytes, plus 8 for object fields, plus 16 for abstract-value fields. The struct is declared at `:60`.
- `validation/validation.goose:19` has **13 table widths**: `[4, 4, 1, 42, 4, 4, 1, 5, 4, 4, 1, 20, 32]`. Its loop uses them at `:29`.

These are 28 planner entries, not 28 independent algorithms. The maintenance cost is that a field change can require a second edit in a distant accounting table. `tests/fact_build_layout.goose:16` constructs a one-element `FactValue` array and checks `bytes_of(values).len` against the manual function. That is useful existing protection.

**What Goose already provides.** `bytes_of(array).len` measures the element bytes of an existing array. It can already replace some ad hoc runtime size measurements, and the test uses it correctly. `const for ... in fields<T>` exposes names and accessors, but not layout metadata (`docs/design/const_for.md:150`). The compiler already computes fixed sizes in `CodeGen::FixedSize` (`src/codegen_types.h:298`); there is no public type-size builtin in `src/builtins.h`. The proposal adds a compile-time, no-instance query, not the ability to inspect bytes for the first time. For default-constructible records, a small library helper around a one-element array is an immediate alternative. Check whether that helper removes the actual maintenance pain before adding a builtin.

**Benefit and downside.** Admission and reports can derive widths from the actual specialized type. Keep explicit ABI checks: `validation/context.c:14` checks 120-byte metadata, `:15` checks a 42-byte signature, and `:16` checks the native context and plan. `size_of<GooseType>()` cannot prove a foreign C layout. The 240-byte native `Context` header must remain a foreign ABI contract. The result is target-specific, not a portable wire-format promise. Reject variable-size types and layout-dependent specialization cycles. Do not turn this into unrestricted field-pointer arithmetic or a general reflection project.

**Performance gate.** The query must fold to a constant, with no value construction or runtime call. Verify all supported fact-build configurations and affected native ABI variants. Compare emitted constants with the existing byte-length tests. No runtime speed gain is assumed.

## 3. Bounded positional file APIs

**Scope: both. Size: medium. Proposed change: standard-library `os::File`, `os::open_read`, `os::open_write`, `os::file_size`, `os::read_at`, `os::write_at`, and `os::close`.** Read and write calls take caller-owned slices and explicit offsets. Define short operations, interruption, EOF, errors, and handle validity. Reuse the existing rename facility where its contract fits.

Slipstream declares four input functions in `src/input.goose:3` and three output functions in `src/redline.goose:9`. They have **27 input calls in eight files** and **five output calls in one file**, excluding declarations and test functions.

Input-call distribution: `src/jit.goose` 5; `src/jit_store.goose` 1; `src/metrics.goose` 3; `src/module.goose` 4; `src/reader.goose` 1; `src/redline.goose` 11; `src/redline_memory_packing.goose` 1; `src/redline_module.goose` 1. Thus **14 input calls in five engine files remain without Redline**. Three are in the metrics driver, rather than the main decoder. The output calls are at `src/redline.goose:16`, `:579`, `:619`, `:624`, and `:630`.

The repeated work is not just opening a file:

- `src/reader.goose:289` refills a caller-owned buffer, retries interruption, and accepts short reads.
- `src/redline.goose:13` drains output with partial-write and interruption handling. `:92` copies opaque source extents through the input buffer.
- `src/redline_module.goose:322` hashes bounded source extents; `src/redline_memory_packing.goose:70` reads a segment window.
- The adapter is architecture-specific: `native/input_linux_x86_64.S:5` rejects other targets. Its four input entry points start at lines 12, 25, 36, and 47; output entry points start at 176, 187, and 195.

**What Goose already provides.** `os::read_file`, `write_file`, `write_file_atomic`, and `append_file` operate on whole file contents (`stdlib/os.goose:15`). `rename_file` already exists at `:23`; do not propose it as missing. `shared_map_readonly` also exists, but mapping is not the required bounded streaming I/O contract. Whole-file reads would violate Slipstream's explicit memory rule.

**Benefit and downside.** Move a reusable OS boundary into Goose while retaining Slipstream's parser and its 64 KiB buffer. The engine-only version needs bounded input; optimizer output publication can be a later layer. This does not port facts, executable-memory services, or guest WASI host calls. Preserve the Linux direct-syscall implementation requirement; a wrapper around C buffered file I/O is not an acceptable substitution for this consumer. An opaque handle still needs explicit lifetime rules, particularly when workers borrow it.

**Performance gate.** Keep the same bounded buffer and syscall cadence. Check three-byte-buffer input, short operations, interruption, offset limits, large opaque sections, worker handle lifetime, and optimizer staged publication. Measure throughput and peak RSS against the current adapter. No per-read allocation or hidden whole-file staging is acceptable.

## 4. Block-scoped cleanup

**Scope: engine, with binary-optimizer use. Size: medium. Proposed change: language `defer`, bound to its lexical block, as scoped in `docs/design/scope_exit_cleanup.md`.** Run reached cleanup blocks in reverse order on normal structured exits, including `return ... from`. Keep destructors and ownership-transfer types out of this first proposal.

The strongest evidence is **six callback wrappers in three engine files**:

- `gc/api.goose:843` (`gc_borrow_payload`) and `:856` (`gc_borrow_array`) set `c.borrowed`, invoke the callback, then clear it.
- `gc/api.goose:871` (`gc_with_callback`) and `:879` (`gc_safepoint`) change and restore callback depth.
- `gc/wasm_adapter.goose:348` (`wasm_gc_with_exact_roots`) begins root publication, invokes a callback, and ends publication.
- `gc/native.goose:989` (`ng_host_borrow`) acquires native access, changes the borrow count, invokes a callback, then restores both.

The explicit complaint is at `gc/api.goose:834`: the callback and all its callees must return normally because an outward return or throw skips restoration. `gc/wasm_adapter.goose:345` repeats the restriction for exact roots. These are documented API constraints, not confirmed bugs in valid callers.

A broader indicator is **86 `cleanup_*` name occurrences on 72 lines in 15 files**, including seven cleanup fields in `Reader` (`src/reader.goose:13`). These count declarations and uses, not 86 independently removable cleanup blocks. `fail` at `:83` abandons leases and destroys resources. Redline also has explicit closes at `src/redline.goose:613`, `:623`, and `:627`.

**What Goose already provides.** `return ... from` and the `exception` library handle error transfer. They do not provide `finally` (`stdlib/exception.goose:1`). The cleanup design document explicitly says it is unimplemented (`docs/design/scope_exit_cleanup.md:31`). Goose's native shared-memory runtime already releases its own abandoned borrows and leases on worker completion; arbitrary application flags and `ss_*` handles do not gain that behavior automatically.

**Benefit and downside.** The callback APIs can permit ordinary outward returns while restoring flags and roots. Cleanup can sit next to acquisition. However, ordinary `defer` **does not replace `Reader.fail` or guarantee cleanup on contained abort, process exit, or a fault**. The design excludes these non-structured exits. Most of the 86 cleanup-name occurrences therefore cannot be claimed as immediate deletion savings. Keep explicit lease-abandon rules until a separate abort-safe resource design exists. Return-value construction, cleanup ordering, and non-local returns are the main compiler risks.

**Performance gate.** No dynamic cleanup list or allocation is needed for the stated lexical rule. Check normal return, nested blocks, loop exits, higher-order returns, and `return ... from`. Compare hot callback code, compile time, and code size. Error and abort tests must show the specified difference, rather than imply universal unwinding.

## 5. Streaming binary codecs

**Scope: both. Size: medium. Proposed change: extend standard-library `binary` with `read_uleb32`, `read_uleb64`, `read_sleb`, `skip_sleb`, `write_uleb`, `write_sleb`, `uleb_size`, and `sleb_size`, plus `binary::read_u64le`, `write_u16le`, `write_u32le`, and `write_u64le`, with streaming overloads for little-endian reads.** Use specialization-time reader/writer callbacks or equivalent static dispatch. Preserve a bounded source and do not allocate an intermediate module buffer. Names here describe the proposed public API, not existing functions.

There are **12 relevant LEB helper definitions in four files**:

- Seven read/validation helpers in `src/reader.goose`: `uleb` at 129, `uleb64` at 134, `uleb_tail` at 144, `signed_constant` at 158, `signed_constant_tail` at 161, `sleb` at 175, and `sleb_first` at 176.
- Two emitters in `src/redline.goose`: `redline_leb` at 32 and `redline_u32` at 78.
- One size helper in `src/redline_locals.goose:32`.
- Two size helpers in `src/redline_memory_packing.goose:19` and `:23`.

The read family has **240 call expressions on 216 lines in 15 files**. Of those, **160 calls in nine engine files remain without Redline**. The largest engine users are `src/jit_compiler.goose` (59), `src/jit.goose` (41), and `src/model.goose` (27). The write/size family has **72 calls on 70 lines in five Redline files**. These figures include helper-to-helper calls, not only public entry calls.

Fixed-width reading has direct duplication: `src/jit.goose:39` (`fixed_bits`) and `src/model.goose:494` (`constant_bits`) both accumulate little-endian bytes into a `u64`. Together they have **11 calls in two engine files**. Redline writes fixed-width immediate bytes at `src/redline.goose:61`.

**What Goose already provides.** `std::parse_uleb` and `format_uleb` exist (`stdlib/std.goose:1024` and `:1036`). They take a complete byte slice or growing output array and use `i64` interfaces. `binary::Reader` exists, but it is a cursor over one complete input slice. `binary` provides `read_u16le`, `read_i16le`, and `read_u32le`; it does not provide this complete streaming, signed, width-specific family. `memory_read` and `unsafe_load` offer endian-aware native integer loads, but they do not implement a refillable parser.

**Benefit and downside.** Centralize signed termination, width overflow, and encoding-size rules. The engine-only proposal keeps decoding and fixed-width reads; emitting and size calculation are optimizer needs. It must retain legal non-minimal Wasm encodings. `redline_u32` intentionally emits five-byte LEBs for backpatching, so a shortest-encoding writer is not an equivalent replacement. `signed_constant` intentionally validates without producing a value; do not add unnecessary value work to the hot path. Slipstream's byte reader also updates a fact hash when enabled.

**Performance gate.** Preserve the inline single-byte path and cold refill/error path. Check every truncated boundary, signed final-byte rule, width limit, accepted non-minimal encoding, and the three-byte-buffer build. Compare native validation and compilation throughput, allocations, emitted code size, and specialization cost. Retain the local implementation if a general helper loses measurable performance.

## 6. Thread completion without one waiter per helper

**Scope: engine only. Size: medium. Proposed change: compiler/runtime `thread_poll(id)` and `thread_wait_any(ids)`, using the same completion and contained-abort state as `thread_wait`.** Poll returns separate done/success states. Wait-any identifies a completed member of the supplied set and its outcome. Keep diagnostic ownership and repeated-observation rules explicit.

This is **one confirmed workaround, not a widespread repeated implementation**. Its cost scales with helper count:

- `gc/native.goose:454` says Goose has a blocking contained-thread join but no pollable status.
- `ng_supervisor` at `:458` starts one contained worker, then waits for that worker for its lifetime. It records poison and collection completion if the worker aborts.
- `ng_open` at `:493` caps logical workers and starts one supervisor for each helper. `NG_WORKERS` is 8 (`:52`), so the configured maximum is **seven tracing helpers plus seven supervisor threads** per Store. Actual admission can be lower.
- `ng_close` at `:505` waits before releasing native storage.

**What Goose already provides.** `thread_spawn_contained` and `thread_wait` exist; `qpoll` polls a queue, not the runtime's worker outcome (`src/builtins.h:114` and `:118`). A worker-written done flag cannot report that worker's unexpected contained abort. `src/runtime/runtime_threads.h:201` releases shared state and Goose regions before publishing completion. `:278` implements blocking wait from this state. There is no public completion poll or wait-any operation.

**Benefit and downside.** A single monitor can wait on the helper set rather than require a supervisor for each helper. This does not justify deleting the poison/acknowledgment protocol. Poll alone must not become a busy loop, and a monitor must wake when a contained worker fails. The main risks are missed wakeups, selecting the same completed ID repeatedly, diagnostic consumption, and use-after-release. Keep IDs valid and match current self-wait and unknown-ID errors.

**Performance gate.** Measure thread count, reserved and resident memory, startup/close cost, and GC pause time. Inject a helper abort and assert poison plus the owner's state after the runtime completion signal. Do not use a delay as proof that a worker has stopped. Seven fewer OS threads is not promised: a single-monitor design still needs one monitor, and small admitted pools save less.

## 7. Data-stack capacity and page accounting

**Scope: engine, with benefit to optimizer users of the same analysis. Size: large. Proposed change: an opt-in compiler/runtime API for `stack_usage`, `stack_prepare`, and `stack_trim`, tied to verified ownership of a live data-stack region.** The contract must report actual capacity, check a requested growth extent before writes, and distinguish live, retained, and released backing. These are proposed operations; their precise owner-token representation needs design.

The repeated burden is substantial:

- **15 fact pools** are enumerated at `src/facts_schema.goose:210`.
- **46 calls to `fact_prepare` in ten files** precede optional fact-storage growth. Counts by file are `facts_abstract` 5, `facts_cfg` 4, `facts_collect` 1, `facts_costs` 1, `facts_merge` 12, `facts_objects` 5, `facts_queries` 1, `facts_schema` 9, `facts_summary` 2, and `facts_values` 6.
- **24 calls to `fact_pool_trim` or `fact_pool_trim_capacity` in seven files** release or retain backing. Sixteen are in `fact_close`, including the report buffer (`src/facts_schema.goose:270`).
- The selected lower-level prepare/trim/helper-cache/abandon/reap family has **19 calls in 12 files**. This count overlaps the wrapper counts; do not add them to claim independent sites.
- `src/facts_values.goose:88` calculates page-rounded growth before pushing scratch words. `src/reader.goose:51` separately budgets native frame, helper, and bookkeeping bytes.

The contract at `docs/function-facts-needs-pages.md:60` states the critical gap: the caller must prove that a target is inside the pool's owned Goose stack span because the native adapter cannot infer the reservation end from an empty slice. The same document describes parent-prefix protection, retained-page ownership, failed page advice, and conservative charges. These are runtime facts that application code should not need to reconstruct indefinitely.

**What Goose already provides.** `os::trim_memory` exists (`stdlib/os.goose:8`). It returns unused whole pages of the current thread's stacks after workload completion. `gs_trim_memory` at `src/runtime/runtime_impl.h:680` knows the true region and stack top, and requires compiler synchronization of cached tops before it runs. This is useful existing behavior, not a missing global trim command. `shared_page_advice` also exists for supported native owner mappings. Neither offers the per-analysis admission/retention contract for ordinary Goose array stacks. `GS_STACK_STATS` reports stack use but does not supply a live per-pool byte-budget API. `gs_stack` currently contains only `top` (`src/runtime/runtime.h:838`).

**Benefit and downside.** Move reservation bounds and ownership validation to the layer that knows them. Keep policy opt-in; ordinary `push` must not gain an atomic accounting operation. An initial useful slice is exact region/capacity reporting plus supported preparation and post-lifetime trim. Full budget enforcement and contained-abort transfer are a larger step. Do not promise a whole-process physical-memory ceiling: native call frames, thread stacks, metadata, and platform page behavior also consume memory.

The main risks are stale cached tops, shared first/last pages, advice that discards live bytes, transparent huge pages, and charging a released or retained page incorrectly. The historical page report contains host measurements, but its old runtime identity is not a new measurement of this Goose revision. The current Linux allocator still advises only the first 2 MiB and ignores that advice result (`src/runtime/runtime_impl.h:593`); that source fact supports an audit, not a numerical RSS claim.

**Performance gate.** Before implementation, measure how often preparation/trim is needed in target validation and compilation workloads. Then compare end-to-end time, peak RSS, actual owner allocations, syscall counts, and retained backing with matched builds. Stop if the added machinery loses time or memory without delivering the required bound. Check parent-prefix preservation, empty pools, simultaneous pool growth, advice failure, and completion-based cleanup. This proposal and Wasm checked growth share runtime work; do not count their cost or benefit twice.

## 8. Goose-owned Wasm target for the optimizer

**Scope: binary optimizer for the requested use case. Size: large. Proposed change: a supported Goose Wasm target through generated C, with checked data-stack growth, a Wasm runtime, and an explicit target/toolchain contract.** A direct Wasm code emitter is not required for the first port.

Two parked reports provide the evidence. They are not in the checked-out Slipstream master tree:

- `feat/optimizer-wasm-build` at `0b9bdbde5ac2fe51b34c1f3db2bc87db42b68032`, `docs/optimizer-wasm.md`.
- `investigate/wasm-target-optimizer` at `483a25a2127b4cd54aeaf19d985a925706e10009`, `docs/optimizer-goose-wasm.md`.

Use `git show <commit>:<path>` to read them without changing the checkout. The reports studied the earlier Slipstream baseline `82e64409bdf91c5d1b0f1e7e56a0fcbda737384a`, not the current survey baseline.

**Three blockers remain distinct.**

1. **No implemented Goose Wasm output target.** Goose emits C and can use a host C compiler (`src/main.cpp:852`, `:862`, `:867`). `--cc` selects a C compiler, not a complete target runtime. `docs/design/wasm.md:17` says the Wasm design is unimplemented. The investigation's `--target wasm32` and `--wasm` probes were rejected. A `parallel_wasm` sample processes Wasm input and emits native code; it is not evidence of Goose Wasm output.
2. **No safe checked data-stack growth.** Native pointer bumps and protected gaps do not protect adjacent partitions inside Wasm linear memory. The earlier small runtime smoke test needed a lower reserve to start, but that did not make optimizer growth safe. The prior optimizer build reported 94 main data stacks and 95 regions; these are historical build counts, not new counts for this revision. A check only after the write is too late. Builders, formatting, prefixes, walkers, pools, and cached tops all need audit.
3. **Slipstream host adapters cannot link into Wasm.** Input/output, fact-page accounting, and summary services use Linux x86-64 assembly. The prior probe also found 64-bit-pointer assumptions in the C validation and scheduler adapters. Memory64 can address a pointer-width mismatch but cannot translate assembly or supply OS semantics. The live services cannot be replaced with dummy stubs.

**What the earlier probes actually proved.** The optimizer's generated standalone and split-runtime C compiled to Wasm objects with Emscripten 4.0.23. The optimizer did not link or run as Wasm. The approximately 9.58 MB and 9.45 MB figures are C source sizes, not Wasm artifact sizes. A small runtime program started under Node after reserve adjustment. A separate native optimizer-entry check changed a scalar fixture from 108 to 96 bytes and preserved its results. Neither is a Wasm optimizer execution proof. The historical native regression/conformance results are not current Wasm coverage.

**Cost from the investigation.** The first checked-growth implementation alone is **10–20 engineering days**. The ordered plan also budgets 0.5–2 days for the target contract, 5–10 for a fixed-partition Wasm runtime, 5–15 for live Slipstream host services, 1–2 for the first real fixture, and 2–5 for an initial capacity assessment. Its total is roughly **5–11 engineering weeks**, before a production support commitment. If fixed partitions cannot meet the selected input contract, relocatable stacks add **20–40 engineering days plus review**. Relocation is conditional, not proved necessary by the stack count.

**Why rank last.** It unlocks a new deployment form but relieves little of the native engine's current maintenance work by itself. It has the highest cost and memory-model risk. If Starshine owns optimization, this specific optimizer deployment benefit disappears. Keep the proposal parked until the product owner confirms that the optimizer must run in a Wasm host.

**Performance and correctness gate.** First test checked growth natively, before porting the runtime. Then run a real optimizer input under Node with no disabled fact groups or fake services; validate the output and compare behavior. Preserve positional I/O and the 64 KiB buffer. Derive capacity limits from target workloads. Measure actual Wasm size, time, and peak memory only after a real linked artifact exists. Cross-compilation, generated C size, and native timings cannot stand in for Wasm runtime measurements.

## Existing features and rejected candidates

These findings prevent the survey from turning every long function into a proposed language feature.

- **Growth-only fill — engine and optimizer; adoption option.** `src/facts_values.goose:98` explicitly uses `push` because `resize` may shrink and invalidate other views. Goose already has `std::push_n` (`stdlib/std.goose:804`), implemented only with pushes. The counted source has zero `push_n` calls. This is a useful local adoption candidate, not evidence that Goose lacks growth-only fill. It does not prove that a compiler intrinsic would be faster. Keep the current budget check before growth, and check the exact specialization's lifetime behavior before replacing the loop.
- **Array copying — binary optimizer; adoption option.** `src/redline_capture.goose:81` and `src/redline_local_cse.goose:51` each copy five arrays with loops: ten copy loops in two transactional edit paths. Goose already has `append` and explicit `copy`. There are 32 `.append` calls in nine counted files, so the operation is already used elsewhere. Named copy helpers or `append` could reduce source repetition. They cannot remove the transaction's need for separate candidate storage or guarantee lower peak memory.
- **Hash maps and sets — both; feature exists.** Goose's `dictionary` has reserve, lookup, insertion, update, removal, and clear (`stdlib/dictionary.goose:25`). Slipstream already uses `dictionary<const u8[:], bool>` for export-name uniqueness (`src/module.goose:97`), the one counted dictionary instantiation. Redline's separate hash table at `src/redline_module.goose:351` has an explicit 64-probe limit and a comparison-byte budget. The ordinary dictionary is not an equivalent replacement for that failure/coverage policy. Do not propose “add a hash map” or promise that all local tables can be deleted.
- **Sort and binary search — engine; feature exists.** Goose has `lower_bound`, `binary_search`, allocation-free `sort`, and `stable_sort` (`stdlib/std.goose:334`, `:345`, `:631`, and `:742`). `fact_values_sort` at `src/facts_values.goose:400` is a local heapsort with explicit work charges. `fact_values_event_at` at `:103` and `fact_query_lower` at `src/facts_queries.goose:46` similarly charge bounded search work. Preserve those admission and failure rules; a shorter unbudgeted call is not automatically equivalent.
- **Bit operations — engine; features already used.** `popcount`, `clz`, and `ctz` exist (`stdlib/std.goose:69`) and have 39 counted calls in seven files. Three local bitmap helpers at `gc/heap.goose:69` have 42 calls in two files. That is concentrated reuse of a small helper family, not 42 independent bitmap implementations. Native atomic bitmap operations have different synchronization needs. This evidence does not justify a new generic bitset or missing-bit-intrinsic claim ahead of the shortlist.
- **Compact indexes and variants — both; features exist.** Goose has index types, relative references, fixed and variable enums, and pools (`docs/reference.md:1740`, `:2297`, and `:2385`). Slipstream's `0xffffffff` sentinels and protocol tags often encode Wasm or native ABI states. An index type tied to one array cannot directly represent every absent/external/packed ID. A broad conversion would need a demonstrated safety or storage gain, not just fewer casts.
- **Typed scratch views — engine; not enough evidence for a new language construct.** The counted source has 642 `f.scratch[...]` accesses on 467 lines in eight files. This shows that compact word storage is important. It does not establish that a new view type is the cheapest solution. For example, `src/facts_queries.goose:76` and `:80` store/load one `u64` as two `u32` words; this also enforces frozen-state rules. Existing structs, helper functions, and field iteration should be assessed first. Do not replace compact pools with per-record allocations.
- **Error propagation — engine; feature exists.** Goose supports multiple results, trailing success flags, `return ... from`, and the `exception` library (`docs/reference.md:3350`). Slipstream deliberately uses process failure or contained abort in `Reader.fail`. A new `Result` syntax alone would not fix cleanup, worker publication, or memory-budget transfer. The specific missing capability is scoped cleanup, not basic error return.
- **Native shared memory and atomic operations — engine; features exist.** Goose already has `SharedOwner`, views, borrows, typed atomic regions, byte copies, and worker leases (`docs/native_memory.md:1`). It also has `UnsafePtr`, `unsafe_load`, and `unsafe_store` (`docs/reference.md:3804`). These may reduce selected scalar adapter functions, but an integer-address JIT/GC ABI is not interchangeable with a capability handle. This survey does not propose adding a second atomic or shared-memory system, or claim the current adapters can all be removed.
- **Inlining controls — engine; defer a new annotation.** The reader separates a hot byte path from a slow refill path (`src/reader.goose:104`), and `src/stack.goose:39` keeps logical operand-stack length separate from storage length. Goose already has `inline fn`, cold-branch heuristics, and stack-top caching (`src/optimize.h:39`). The old page-accounting report also describes report buffers enlarged by inlining. That calls for inspection of an exact current build, not an unmeasured `noinline`/`cold` language proposal. A logical stack cursor also supports validator-specific dead-code semantics; it is not merely a missing vector feature.

## Count reproduction

Run the following read-only Python script from any directory with access to the local Slipstream repository. It reads the pinned commit with `git show`; it does not check out a branch or use local experiment edits. The filter keeps real functions such as `ng_test`, `native_gc2_test`, and `runtime_ref_test`. Names alone do not prove reachability, so the counted set and exclusions are explicit.

```python
import re
import subprocess

ROOT = '/home/dev/Projects/slipstream'
REV = '748ebe9b45bda5bbb658b371d5c38f41e2164e83'

def git(*args):
    return subprocess.check_output(['git', '-C', ROOT, *args], text=True)

def blank(text):
    return re.sub(r'[^\n]', ' ', text)

paths = [p for p in git('ls-tree', '-r', '--name-only', REV).splitlines()
         if p.endswith('.goose')
         and p.split('/')[0] in ('src', 'gc', 'scheduler', 'validation')
         and p not in ('gc/test.goose', 'gc/bench.goose')]
lex = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', re.S)
functions = re.compile(r'\b(?:thread_fn|fn)\s+(\w+)\s*(?:<[^\n]*?>)?\s*\(')
source = {}
raw_lines = 0
excluded = 0
for path in paths:
    raw = git('show', REV + ':' + path)
    raw_lines += len(raw.splitlines())
    text = lex.sub(lambda m: blank(m.group()), raw)
    spans = []
    for match in functions.finditer(text):
        start = text.find('{', match.end())
        semi = text.find(';', match.end())
        if start < 0 or 0 <= semi < start:
            continue
        end, depth = start + 1, 1
        while depth and end < len(text):
            depth += (text[end] == '{') - (text[end] == '}')
            end += 1
        name = match.group(1)
        test = (re.search(r'(^test_|_test_|_selftest(?:$|_))', name)
                or path.startswith('src/facts_') and name.endswith('_test')
                or 'fixture' in name
                or name == 'main' and (path.startswith('src/facts_')
                    or path in ('src/bench.goose', 'src/exec_bench.goose')))
        if test:
            spans.append((match.start(), end))
            excluded += 1
    for start, end in reversed(spans):
        text = text[:start] + blank(text[start:end]) + text[end:]
    source[path] = text

def calls(*names):
    return r'(?<!fn )\b(?:' + '|'.join(names) + r')\s*\('

patterns = {
    'extent guards': r'(?:0xffffffffffffffff|18446744073709551615|0x7fffffffffffffff|9223372036854775807)\s*[-/]',
    'input calls': calls('ss_input_open', 'ss_input_size', 'ss_input_read', 'ss_input_close'),
    'output calls': calls('ss_redline_open', 'ss_redline_write', 'ss_redline_rename'),
    'cleanup names': r'\bcleanup_\w+',
    'page calls': calls('ss_facts_prepare', 'ss_facts_trim', 'ss_facts_trim_capacity',
                        'ss_facts_cache_helpers', 'ss_facts_abandon', 'ss_facts_cache_reap'),
    'fact_prepare calls': calls('fact_prepare'),
    'pool trim calls': calls('fact_pool_trim', 'fact_pool_trim_capacity'),
    'LEB read calls': calls('uleb', 'uleb64', 'uleb_tail', 'sleb', 'sleb_first',
                           'signed_constant', 'signed_constant_tail'),
    'LEB write/size calls': calls('redline_leb', 'redline_u32', 'redline_uleb_size',
                                 'redline_packing_uleb', 'redline_packing_sleb'),
    'fixed read calls': calls('fixed_bits', 'constant_bits'),
    'push_n calls': calls('push_n'),
    'bit-count calls': calls('popcount', 'clz', 'ctz'),
    'bitmap helper calls': calls('gc_bit', 'gc_set_bit', 'gc_clear_bit'),
    'dictionary instances': r'\bdictionary\s*<',
    'append calls': r'\.append\s*\(',
    'scratch accesses': r'\bf\.scratch\s*\[',
}
print('scope:', len(paths), 'files;', raw_lines, 'lines;', excluded, 'excluded functions')
for label, pattern in patterns.items():
    sites = []
    for path, text in source.items():
        for match in re.finditer(pattern, text):
            line = text.count('\n', 0, match.start()) + 1
            # This match constructs INT64_MIN, not an extent check.
            if label == 'extent guards' and (path, line) == ('src/redline_instructions.goose', 113):
                continue
            sites.append((path, line))
    print(label, len(sites), 'occurrences;', len(set(sites)), 'lines;',
          len({p for p, _ in sites}), 'files')
    if label in ('input calls', 'LEB read calls'):
        engine = [(p, n) for p, n in sites if not p.startswith('src/redline')]
        print('  engine:', len(engine), 'calls;', len({p for p, _ in engine}), 'files')
    # To inspect every matching location, uncomment:
    # print(sites)
```

## Validation and limits

The count script above was extracted from this report and executed against the pinned Slipstream commit. Its output reproduced the occurrence, line, file, and engine-only counts. Helper-definition counts, the two width planners, and the six callback wrappers were checked against their source. Source references were checked against the named revisions. `git diff --check` passed.

Only `docs/goose-for-slipstream-survey.md` changes from the Goose baseline. Slipstream was read only; its pre-existing local experiment files were not changed. Checkpoints record the scope, ranked lists, and detailed evidence.

No compiler feature was implemented. No benchmark, native runtime test, or Wasm build was run for this survey. There is no behavior change to measure. The performance gates above describe work required before an implementation lands; historical probe results are labeled separately. Source counts establish maintenance reach, not execution frequency, defect counts, speed gains, or proven memory savings.
