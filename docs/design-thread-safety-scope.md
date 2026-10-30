# Thread safety scope for Goose

## Decision and evidence baseline

Preserve Goose's existing isolated-worker model. Start upstream with a small documentation clarification of its native-code trust boundary. Develop shared atomics as a separate, capability-based feature; do not expose atomic operations on ordinary Goose references. Slipstream's current parallel compiler needs an atomic job counter and safe publication/lifetime rules, but no new general-purpose lock. An optional native-call contract check is the smallest useful additional compiler check. A full ownership system is outside this proposal.

This is a read-only source study dated 2026-10-30; only this document is added. Evidence is pinned to:

- Goose fork baseline `dd8c82c55e65706e5f3d54f0befc57a4dbd8a129`, branch `design/goose-thread-safety-scope`.
- Locally available upstream `refs/remotes/upstream/master`, `0357b1c2e261fa0680008e79d6879f9ccc7aedb9`. This is a comparison snapshot, not a claim about today's remote tip or maintainer approval.
- Slipstream `/home/dev/Projects/slipstream`, HEAD `b3e8028995cc5e1744673f843827889f913e76d6`. Its unrelated modified `experiment.md` and untracked `experiment-results.md` were not used or changed.

Paths and line numbers below refer to those snapshots. Goose paths are relative to this repository; `Slipstream:` paths are relative to the checkout above. Upstream evidence is explicitly marked and can be reproduced with `git show 0357b1c2:<path>`. Estimates are engineering judgments for implementation, review preparation, and focused tests, not measured work. No compiler, runtime, or Slipstream tests were executed for this source-only study.

The supplied premise needs correction: native threads share an address space, but ordinary Goose data is already isolated. A worker gets copied arguments, its own data stacks, and copied globals. The gap is native shared state reached through FFI and scalar handles, plus the fork's explicitly unsafe facilities. Saying simply that Goose gives no race protection would misdescribe both checkouts.

## Inventory

| Area | Existing behavior and evidence | Gap or implication |
| --- | --- | --- |
| Declaration | `thread_fn` is top-level, cannot be inline or have default parameters (`src/parser.h:807–845`). Entry signatures cannot be generic, return values, or omit parameter types (`src/typecheck_calls.h:3729–3764`). | No escaping thread closure needs a new capture analysis. Ambient globals and transitively called helpers are the relevant captures. |
| Starting and joining | `thread_spawn(worker, args...)` and `thread_spawn_contained` resolve a named worker and check argument types/index-bearing values (`src/typecheck_builtins.h:224–275`). `thread_wait` optionally appends contained-abort diagnostics (`:278–282`). Ordinary calls to a worker are forbidden (`src/typecheck_calls.h:1383–1388`). | Containment recovers an abort; it does not undo arbitrary native writes. |
| Transfer classification | `IsFlat` recursively excludes references, slices, and native capability types (`src/typecheck_types.h:356–365`). Entry parameters also admit direct `SharedView`, `SharedAtomicU32`, and `SharedAtomicU64` (`src/ast.h:355–358`, `src/typecheck_calls.h:3752`). | Owners, active accesses, and `UnsafePtr` are not sendable. The exception is for direct capability parameters, not arbitrary aggregates containing them. Flat integers can still conceal addresses. |
| Globals and call graph | `CheckThreadGlobals` walks specialized calls, dispatch alternatives, and formatting helpers, admitting flat globals or immutable static-backed views (`src/typecheck.h:3633–3688`). It rejects extern calls from packages marked `main_thread_only`. | A mutable flat global is copied, not forbidden. A `let` binding alone does not establish deep immutability or sufficient lifetime. Unmarked externs remain trusted. |
| Generated C | `ThreadGlobals` finds used globals; spawn serializes values rather than copying resizable headers (`src/codegen_builtins.h:1063–1180`). The worker allocates its global instance (`:1261–1263`); `GS_GL` selects it through TLS (`src/codegen.h:1496–1502`). | Native pointer bits inside integers are copied unchanged. Compiler isolation cannot make the pointee private. |
| OS threads | `gs_thread_start` copies the packet and starts detached Windows `CreateThread` or POSIX `pthread_create` workers (`src/runtime/runtime_threads.h:224–275`). Completion uses a registry protected by a mutex and condition variable; `thread_wait` waits on that registry (`:188–216`, `:278–310`). | The language join is a completion barrier even though POSIX threads are detached; do not assume it calls `pthread_join`. Cleanup precedes completion publication. |
| Synchronization available to Goose | Builtins `qput`, `qget` (including timeout form), `qpoll`, `qlimit`, `thread_wait`, and `hardware_threads` (`src/builtins.h:112–119`). Queues are selected by value type (`src/codegen_builtins.h:8–15`), with protected queue state (`src/runtime/runtime_threads.h:317–325`, `:386–425`). | These are builtins/runtime facilities, not a standard-library mutex module. Queue transfer requires flat data and cannot transport the fork's native capabilities (`docs/native_memory.md:3–8`). |
| Runtime locks | Private `gs_mutex`/`gs_cond` map to Windows SRW locks/condition variables or pthread mutexes/condition variables (`src/runtime/runtime_threads.h:79–107`). | Existing internal locks do not provide a user-visible shared-data abstraction. No public general mutex, condition variable, RW lock, or semaphore API is declared in `src/builtins.h`; `stdlib/*.goose` adds none. |
| TLS | `GS_TLS` is `__declspec(thread)` for MSVC and `__thread` otherwise when threads are needed (`src/runtime/runtime.h:137–145`). Stack state and the current global-instance pointer are TLS (`:1016–1024`); runtime thread ID/containment also use TLS (`src/runtime/runtime_impl.h:61`, `:184`). | Worker-local globals already serve the ordinary language use case. There is no user-declared TLS keyword/key API, and no need to add one to support Slipstream scratch data. |
| Fork atomics | Constructors, indexed regions, lock-free query, load/store/exchange, fetch add/sub/and/or/xor, and strong CAS already exist (`src/builtins.h:76–91`). Orders are validated statically (`src/typecheck_builtins.h:158–169`); codegen emits native `__atomic_*` operations (`src/codegen_builtins.h:92–148`). | These are not missing fork features. They are coupled to shared allocation, capability validation, atomic-region exclusion, and worker leases. They cannot safely be cherry-picked as a few C builtin wrappers. |
| Fork shared storage | Allocation, bounded views, exclusive range borrows, readonly mappings, generation validation, and owner-thread close are documented in `docs/native_memory.md:23–74`, `:82–125`, `:129–149`. Spawn captures leases and worker cleanup releases them (`src/runtime/runtime_threads.h:201`, `:241`, `:269`, `:694–732`). | Runtime range checks cover safe shared capabilities, not native handles or arbitrary external mutation. Ordinary borrows conflict rather than waiting like a lock. |

The upstream snapshot already contains the same basic worker boundary: `src/builtins.h:78–85` declares threads/queues and `src/typecheck.h:3356–3410` contains static-view/global checks. Its builtin inventory has no fork shared-memory/atomic surface. The initial work should therefore not be framed as introducing worker isolation to upstream.

### Documentation and target limits

Tutorial section 14 (`docs/tutorial.md:1370–1416`) correctly explains copied globals and flat messages, but its unqualified “no shared mutable memory”, “no data races”, and “no locks, atomics or memory ordering” are too broad for this fork. They describe ordinary isolated Goose values; FFI can violate the assumption, and the fork has explicit native atomics. Upstream section 14 begins at line 1385 in the comparison snapshot and similarly needs the FFI qualification, without advertising fork-only APIs.

Section 18 (`docs/tutorial.md:1558–1609`) discusses lifetimes, recursion, whole-program compilation, reuse, and v1 omissions. It neither establishes thread synchronization nor documents the native-handle escape. Add a short limitation there and cross-reference section 14. Section 19 already says exported entry points are not thread-safe and must be called on the initialization thread (`docs/tutorial.md:1662`); a thread-safety proposal must retain that host restriction.

The in-memory TinyCC runner rejects thread-using code because it cannot place TLS (`src/main.cpp:2040–2044`). Bundled `third_party/tinycc/include/stdatomic.h` is not proof that Goose's JIT supports threads or shared atomics. Fork generated C rejects TinyCC and non-GCC/Clang native atomics, and requires always-lock-free cell width plus 64-bit generation operations (`src/codegen_builtins.h:98–106`). Only Linux x86-64 GCC/Clang native execution is treated as verified here, consistent with `docs/native_memory.md:110–117`. Windows thread support does not imply MSVC atomic support.

## Layer 1 runtime surface

### Minimum useful atomics

For the actual Slipstream scheduler, one unsigned 64-bit `fetch_add` with Relaxed order is sufficient to claim a unique job. Initialization/sealing happens before spawn; result reads happen after every join. Its C adapter makes exactly these choices (`Slipstream: scheduler/native.c:10–32`, `:75–88`, `:103–119`). A completion flag becomes necessary only if the coordinator consumes results before joins. In that variant use a Release store and Acquire load, and never read an ordinary result slot before its corresponding publication.

For a small reusable language surface, retain the fork spellings and semantics:

- Opaque `SharedAtomicU32` and `SharedAtomicU64`, constructed only in aligned registered shared storage; never `atomic_load(&ordinary_variable)`.
- `atomic_load`, `atomic_store`, `atomic_fetch_add`, and strong `atomic_compare_exchange`, plus the constructor and `atomic_is_lock_free`. CAS returns `(observed, exchanged)` and has explicit success/failure orders. Add u64 first for Slipstream, then u32 for compact status tables.
- Accept the existing five compile-time orders. Loads disallow Release/AcqRel; stores disallow Acquire/AcqRel; failure orders must be valid loads and no stronger than success. No Consume, runtime order expressions, or standalone fences in the first surface.
- Defer exchange and fetch sub/and/or/xor from the upstream extraction, though they remain supported in the fork. Defer atomic arrays until indexed completion tables have a real consumer.

Do not claim that these operations alone make native pointers safe. Lifetime must cover the instruction, not merely a preceding validity test. Storage must be naturally aligned even if Goose's copied capability wrapper is packed. Atomic bytes must be inaccessible to ordinary loads/stores, and close must be refused while worker leases or accesses are active. Preserve overflow, stale generation, failed-spawn rollback, and contained-abort cleanup rules from the fork.

A safe upstream extraction therefore has a prerequisite: the bounded owner/view/access and worker-lease substrate. Keep that substrate narrow (anonymous storage, scalar read/write, range exclusion, close); defer file mapping, page advice, unsafe pointers, and indexed atomic arrays. This is a substantive language extension requiring maintainer agreement. If upstream declines shared mutable storage, retain the atomics in the fork. Publishing raw address atomics to avoid the prerequisite is not an acceptable substitute. A separate process-lifetime atomic-object API would avoid explicit close but introduce a second API and retained allocations; do not build it just to make the diff smaller.

### Minimum useful locks and TLS

The inspected source pattern needs **zero additional locks**: jobs are immutable, claims are atomic, outputs have one writer, and readers wait for completion. Preserve queues for producer/consumer work. A busy-spin CAS loop is not a suitable default general lock, particularly with bounded worker counts and contained aborts.

If a later consumer must mutate one compound shared record, the smallest coherent lock abstraction is an opaque mutex tied to a bounded shared region. Proposed API concepts (not existing Goose syntax) are create, acquire returning a thread-local guard/access, release, and owner close. Acquisition grants ordinary access only through that guard; it must not make ordinary Goose arrays shareable. No recursive locking, fairness promise, timed locking, public condition variables, or RW locks initially. A nonblocking try-acquire can wait for a demonstrated need.

Reuse OS mutex implementations internally, but add ownership and lifecycle semantics: mutex storage cannot be byte-copied as a native lock; capabilities can be copied; only the acquiring thread releases; a lock cannot close while held, waiting, or leased. Integrate range exclusion so unlocked ordinary borrows cannot race a guarded access. Do not allow a lock around an arbitrary reference to bypass the transfer checker.

Containment is the hard part: an abort inside a critical section may leave the protected record inconsistent. Cleanup must poison the mutex/region and wake waiters with failure, or terminate the process under an explicitly documented policy. Silently unlocking and permitting continued access is unsafe at the application-invariant level. Choose poisoning for a recoverable API and test it before shipping. This makes a user mutex a separate medium-sized feature, not a wrapper-only PR.

No new TLS API is proposed. Keep per-worker arrays and scratch local and use copied globals for worker configuration. A public TLS key API with destructors would add an unrelated lifetime problem.

### C lowering by target

| Target/backend | Atomics | Locks, threads, TLS | Proposed support boundary |
| --- | --- | --- | --- |
| Linux/other POSIX with GCC or Clang | Existing generated `__atomic_load_n`, store, fetch-add, strong compare-exchange, with constant `__ATOMIC_*` orders and capability checks. Require lock-free u64 generation as well as requested cell width. | `pthread_mutex_*`, `pthread_cond_*`, `pthread_create`; `__thread`. | Linux x86-64 is the verified baseline. Other POSIX/architectures need native execution tests; reject unsupported widths rather than use hidden library locks. |
| macOS with Clang | Same GNU-compatible atomic builtins, subject to capability checks. | pthread primitives and `__thread`; existing queue timeout special case uses `pthread_cond_timedwait_relative_np` (`src/runtime/runtime_threads.h:339–352`). | Source path exists; this study does not establish execution support. Test both supported CPU families before promising portability. |
| Windows with GCC/Clang | Same builtin lowering if the frontend provides the macros and lock-free guarantees required by generated C. | SRWLOCK, condition variables, `CreateThread`; TLS selected by `_MSC_VER`. | Validate exact toolchain, including clang-cl, rather than infer support from the compiler name. |
| Windows native MSVC | Current fork emits a capability error. A future adapter could use Interlocked operations on naturally aligned native storage; stronger SeqCst behavior for weaker requested orders is acceptable. Generation publication must also be implemented. | Existing Windows primitives and `__declspec(thread)`. | Separate port, including all order/width/lifetime tests. Do not describe Slipstream's `_InterlockedExchangeAdd64` adapter as Goose support. |
| Embedded TinyCC JIT or external TinyCC atomic build | Reject; current checks are explicit. | Embedded JIT cannot place required TLS. | Keep deterministic diagnostics; bundled atomic headers do not change this. |
| WebAssembly/browser or another unsupported OS | No portable lowering established by this runtime's Windows/POSIX split. | Needs an explicit host thread/shared-memory/TLS integration. | Out of scope; do not silently lower atomics to ordinary operations or claim Wasm support because Slipstream compiles Wasm. |

No handwritten CPU instruction selection is needed for the first upstream native implementation: the C compiler selects instructions. Synchronization guarantees belong to the language/runtime contract, not to incidental x86 behavior. Preserve separate-runtime and amalgamated-runtime behavior; `src/main.cpp:553–587` assembles runtime sections, and `src/runtime_inline.h` mirrors the emitted runtime.

### Size, compatibility, and proof

Estimates include focused tests/docs, exclude generated mirrors, and assume familiarity with this compiler. Dependencies mean the rows are not independent calendar commitments.

| Piece | Estimated changed lines / effort | Compatibility and placement | Tests required before landing |
| --- | --- | --- | --- |
| Clarify isolated values versus native shared state | 25–60 lines, half to one day | No behavior change; immediate upstream candidate. Fork additionally links native-memory docs. | Check each assertion against upstream code and validate tutorial examples/links. |
| Runtime synchronization contract tests | 100–250 lines, 1–3 days | Additive upstream candidate using existing APIs. | Spawn snapshots globals; helper/format transitivity; queue transfer; repeated contained joins; completion visibility through a controlled C fixture. |
| Minimal shared capability substrate | 800–1,500 lines, 1–2 weeks | Medium/high review risk; new semantics, zero changes to ordinary value behavior. Fork first; upstream only by agreement. | Stale aliases, overlapping/disjoint borrows, owner-only close, bounds overflow, alignment, close during worker execution, nested workers, failed creation and abort cleanup. |
| First u64 atomics | 300–600 lines, 3–5 days after substrate | Additive; unsupported backends fail explicitly. Upstream candidate after prerequisite. | Exact-once concurrent claims, overflow wrap, CAS success/failure, invalid orders, no mixed ordinary/atomic access, generated C inspection, GCC/Clang debug/release. |
| U32 and publication sample | 150–300 lines, 2–3 days | Additive follow-up upstream candidate. | Release/Acquire publication of disjoint payloads, reject wrong widths/alignment, capability packing tests, weak-memory hardware where supported. |
| User mutex with poisoned guard cleanup | 500–1,000 lines, 1–2 weeks after substrate | No current Slipstream need; runtime blocking/deadlock and abort risks. Fork prototype only until justified. | Contention, exclusion, wrong-thread/double release, close with waiters, reentrancy rejection, poison after abort, wake all waiters, guard/borrow overlap. |
| MSVC atomic adapter | 250–500 lines, 3–7 days with Windows CI | Separate portability PR after semantics stabilize. | Same atomic tests on Windows, packing and generation operations included. |

Existing regression anchors include `test/threads/thread_globals.goose`, `thread_static_views.goose`, `thread_resizable_arguments.goose`, `runtime_threads_lifecycle.c`; `test/memory/shared_atomics.goose`; the `test/errors_tc/shared_atomic_*` order cases; and `samples/32_shared_jobs.goose:7–31`. These are test assets, not new results from this study. Run ASan/UBSan for alignment/lifetime and TSan for instrumented C paths where supported; stress tests supplement but do not prove memory-order correctness. Tests that only check a final counter miss early-publication races. Native assembly adapters require separate review because sanitizer instrumentation may not observe their accesses.

## Layer 2 compiler boundary

### Keep the existing rule and make the native trust boundary explicit

The smallest structural boundary check is already implemented. Keep its categories:

1. Flat values are copied into worker-owned storage, including recursively flat variable-size values.
2. A global with immutable static-backed views is allowed only with proven static provenance; `const` on a view is insufficient by itself.
3. Explicit registered shared views/atomic capabilities may cross as direct arguments, with runtime leases. Owners and active access/guard tokens stay thread-local.
4. Other references, slices, capability-containing aggregates, index-dependent values, and unsafe pointers do not cross. Do not allow a general `shared` annotation on an ordinary mutable object to waive these rules.

Rejecting all mutable globals would break valid isolated-worker code and would not address Slipstream's actual native handles. A new syntactic capture scan would be weaker than the existing specialized call-graph walk. No ownership inference, move checking, arbitrary alias tracking, or Rust-style lifetime system is proposed.

For additional protection, prototype an **opt-in strict worker-native contract** in the fork. Extend the existing `main_thread_only` mechanism with a per-extern classification: main-thread-only, explicitly worker-callable under a documented native contract, or unclassified. Under strict mode, reject both main-thread-only and unclassified externs reachable from a worker. Classify the exact extern declaration/symbol rather than a whole package, since one adapter exposes both worker reads and coordinator-only destruction. The annotation is an audited assertion about native code, not a proof that any combination of arguments is safe.

This is the smallest useful enforcement for the Slipstream pattern: new native escape paths cannot silently join the worker call graph. It does **not** infer that a scalar is a pointer or prove disjoint addresses. To enforce native ownership itself would require typed adapters or replacing the handles with Goose capabilities; that is a separate migration, not a small compiler check.

### Tracking and pipeline placement

Reuse `IsFlat`, `StaticViewsOnly`, and `IsSharedSendable`. Track per-specialization reachable global definitions, transitive calls, dispatch targets, formatting helpers, and extern classifications. Preserve source locations and a predecessor edge so an error can name the worker, helper chain, and offending declaration. Use a visited set/fixed-point treatment for recursive graphs; do not reclassify globals by lexical spelling.

Keep parameter checks at `EnsureThreadSpec` and spawn argument checking. Add native-contract enforcement beside `CheckThreadGlobals`, invoked after thread specializations have checked bodies (`src/typecheck.h:3373–3383`) and before code generation/optimization can erase relevant calls. Walk checked selected constant branches, not rejected/inactive source arms. The existing walk covers dispatch and formatting at `src/typecheck.h:3677–3679`; retain those edges and test bound function arguments and recursive helpers. `src/packages.h:135`, `:163` currently parses the package-level main-thread restriction; per-extern metadata and the opt-in CLI setting are new work.

The checker must also classify explicit unsafe pointer conversion/load/store builtins reached from workers under strict mode. Otherwise a worker can reconstruct a pointer from a copied integer without making an extern call. Reject such operations unless a narrowly identified audited native adapter is explicitly trusted; an unrestricted function-level exemption would defeat the check. Builtins with known thread-local behavior and safe shared-capability operations remain allowed.

Default mode stays source-compatible. Strict mode should emit hard errors, not warnings hidden in successful builds. Do not enable it upstream by default until native packages have a migration path. A later upstream opt-in proposal is plausible, but the initial Slipstream annotation policy belongs in the fork.

### Paper analysis of the current Slipstream compile path

This is a source trace and acceptance/rejection analysis, not an executed compiler verdict or a complete native race audit.

| Operation and source | Current structural boundary | Proposed strict mode before annotations | Remaining responsibility after annotations |
| --- | --- | --- | --- |
| `compile_parallel` seals scheduler jobs and snapshots module metadata (`Slipstream: src/jit_parallel.goose:277–285`; `src/parallel.goose:56–82`). | Coordinator work; no rejection. | No worker-boundary rejection merely for this coordinator-only setup. | Seal before spawn; no native mutation of supposedly immutable metadata while workers run. |
| Worker spawn passes scheduler/context, runtime-type base, per-worker arena address, GC pointers, summary, report base, flat configuration, and scalar sizes (`src/jit_parallel.goose:317–320`; signature `:225–227`). | Scalars and flat records pass. Neither address arithmetic nor `u64` parameter names establish ownership. | Arguments still pass. Do not misleadingly diagnose all `u64` as shared pointers. | Keep backing storage alive, validate sizes, and keep arenas/reports disjoint. |
| Worker allocates arrays, scratch, and a 64 KiB input buffer locally (`src/jit_parallel.goose:228–234`). | Accepted; no parent references captured. | Accepted. | Native calls must not retain pointers to these locals beyond their valid lifetime. |
| Worker reads snapshot through `ss_validation_info(context, info)` (`src/jit_parallel.goose:228`; extern `validation/validation.goose:49`). | Accepted FFI call with worker-local output reference. | Rejected as unclassified worker-reachable extern. | Audited contract: sealed snapshot, concurrent readonly access, synchronous output copy. |
| Worker gets FD/job and claims a slot (`src/jit_parallel.goose:235–238`; externs `validation/validation.goose:57–59`). | Accepted; scalar native handle opaque to compiler. | Reject unclassified `validation_scheduler_fd`, `validation_scheduler_claim`, and `validation_scheduler_job`. | Claim uses atomic counter; jobs/FD metadata immutable. Reading the same FD needs positional I/O, not a racing shared file offset. |
| `compile_native_body` writes into the worker's computed arena and optional report slot (`src/jit_parallel.goose:253–255`). | Local Goose state is checked; raw address partition is not. | Transitively reached unclassified externs are errors, even through helper/format paths. | Audit emitted-code/native write adapters and bounds; the compiler does not prove arithmetic partitions or unique job ownership. |
| Report writes a slot (`src/jit_parallel.goose:257`; `scheduler/native.c:103–113`). | Accepted. | Reject unclassified `validation_scheduler_report`. | Exactly one writer per slot. `status != 0` is an ordinary check, not a competing-writer lock. Report does not publish to live readers. |
| Coordinator joins all workers, then reads results, copies code, and frees storage (`src/jit_parallel.goose:323–366`). | Accepted. | No new worker-call rejection for coordinator-only cleanup. | Never free early or short-circuit joins; do not move result reading before joins without publication atomics. |

The validation pool follows the same pattern (`Slipstream: src/parallel.goose:86–121`, `:125–174`): local buffers/arrays, scalar scheduler/snapshot handles, result publication by ownership plus join. `managed_types_seen`, `gc_allocations_seen`, and `gc_exceptions_seen` are accumulated in workers and reduced by the coordinator at `:112–119`, `:163–166`; copied mutable globals are useful here and must remain legal.

Thus a new immutable/local/shared argument rule alone rejects **nothing additional** in these inspected worker signatures and leaves the important native obligations unchanged. The proposed strict native-call rule would reject the concrete unclassified calls listed above until annotated. That is deliberate migration friction, not evidence that those calls are currently racing. There will be further transitive native declarations to classify; this study does not claim the table is an exhaustive annotation manifest for the full JIT.

For stronger enforcement, migrate scheduler/metadata/output adapters to typed bounded capabilities in stages: immutable snapshots use readonly access; atomic counters use native atomic capabilities; output slots use disjoint checked borrows; all worker-visible allocation lifetimes use leases. Some current JIT/GC FFI still needs raw addresses, and safe capabilities intentionally cannot convert to them (`docs/native_memory.md:244`). Do not promise a drop-in replacement. A checked native adapter interface would need its own design.

### Limits, size, risk, and tests

The proposed check misses wrong native annotations, shared state inside C/assembly, integer handles hidden in serialized data, premature native free on the coordinator, two writes to the same native job slot, inadequate native ordering, deadlock, starvation, and logical bugs in copied configuration. A readonly view does not stop another native actor writing the same bytes. A worker-local scalar handle is not a worker-local resource. No global data-race-freedom claim follows from this layer.

Preserving the existing structural rule needs documentation and regression coverage, approximately 100–200 test/doc lines and 1–2 days; it is upstream-sized. Adding strict native classification, diagnostics, unsafe-builtin coverage, and an opt-in setting is approximately 350–700 lines and 4–8 days. Auditing and annotating Slipstream's transitive native API is additional work, tentatively 3–7 days for the compile path and longer if JIT/GC contracts need repair. A capability migration is a separate multi-week project. These estimates exclude general ownership analysis.

Default-off enforcement has low compatibility risk; default-on enforcement breaks existing FFI-heavy workers, including Slipstream. Coarse package annotations would permit too much. Keep this fork-only initially, then offer an independent optional-check PR if upstream wants it.

Required tests:

- Accept flat copied mutable globals, worker-local arrays, static literal-backed globals, and direct allowed shared capabilities. Preserve existing queue and variable-size argument tests.
- Reject direct and nested ordinary references/slices, nonstatic const views, owner/access/unsafe pointer arguments, capability-containing aggregates, and globals with hidden references. Existing `test/errors_tc/thread_global*.goose` and `thread_flat.goose` are anchors.
- Strict mode rejects unclassified/main-thread-only externs reached directly, recursively, through generic helpers, dispatch, formatting, or bound function arguments; report a reproducible worker-to-call path. Accepted native annotations must be exact, and inactive constant branches must not cause errors.
- Strict mode rejects unsafe pointer operations in worker-reachable helpers even when the original address crossed as an integer. Ordinary mode retains existing unsafe behavior.
- Add a small Slipstream-shaped fixture with copied options, local scratch, audited snapshot read/claim/report, and coordinator-only destroy. Confirm strict errors before annotations and acceptance afterward. Deliberately demonstrate that duplicated integer addresses still pass structural checks so the documented limitation remains visible.
- After implementation, run Slipstream's native scheduler tests and parallel compiler regressions, including contained failure and all-worker joins. Compare serial/parallel outputs. This is acceptance work for the implementation, not a claim of validation performed here.

## Recommended landing order

1. **Upstream first: a 25–60-line documentation-only PR qualifying tutorial sections 14 and 18.** State that isolation and race protection apply to ordinary Goose values; copied integers can name shared native state; extern/native adapters must supply synchronization and lifetime discipline. Mention existing copied globals and queues, not fork-only atomics. Preserve the section 19 host-thread restriction. Suggested title: “Clarify the native-code boundary of thread isolation.” This is small enough to open immediately after checking against the then-current upstream tip; this study does not publish it.
2. **Upstream: focused tests/documentation for existing spawn, queue, and completion guarantees.** Keep this independent of new types or syntax, about 100–250 lines. It establishes the contract later shared-memory work relies on.
3. **Fork: enable the strict native-call prototype and audit the Slipstream compile path.** Land policy, diagnostics, and tests together; migrate annotations separately. No upstream default behavior change and no promise that integer handles become safe.
4. **Discuss the shared-storage extension with upstream, then extract the minimal capability substrate.** Separate storage/borrow behavior from worker lease integration only if every intermediate commit rejects unsupported transfers and remains safe. Do not upstream file mapping, unsafe pointers, or page advice with it. If the maintainer declines, stop this upstream track and keep the fork implementation.
5. **Upstream candidate after the substrate: u64 constructor, load/store, Relaxed claim counter, and strong CAS with validated orders.** Include lifetime and concurrent-claim tests. Follow with u32/publication tests and, only when needed, indexed completion regions and the remaining atomic operations.
6. **Portability follow-ups: validate non-Linux GCC/Clang targets, then add a separate MSVC atomic adapter if wanted.** Preserve explicit TinyCC/unsupported-target rejection throughout.
7. **Only with a demonstrated compound-data consumer: prototype a guarded mutex with poisoning in the fork.** Seek upstream agreement separately. Slipstream's present worker pool does not justify this work, and no public TLS API is needed for either layer.
