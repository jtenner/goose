# Native benchmark command

Status: proposed design; no implementation in this change. Command spelling is
`goose bench`; the fork's installed executable is `goose++ bench`.

## Purpose and boundaries

One input Goose file declares its benchmarks. A benchmark is a normal named
function prefixed by `bench` and a string literal:

```goose
bench "Sum generated integers" fn sum_generated() -> i64 {
    var total: i64 = 0;
    for i in 1000000 { total += i; }
    total
}
```

**One call is one timed sample.** The body is the work, including its ordinary
local cleanup on return. The author supplies no timer, harness repetition loop,
registration list, or output protocol. Algorithmic loops belong in the body;
loops whose sole purpose is collecting samples do not. The result is the
checksum and is consumed outside the timer. Different results from any completed
calls for the same benchmark/configuration fail the run, including warmups and
thermally rejected calls. This detects nondeterminism, not algorithmic correctness.

The function's qualified Goose name is the stable benchmark key. Its string is
the human label; labels may repeat and may change without changing identity.
File identity and build configuration qualify keys across files and experiments.
`bench` is declaration metadata, not a runtime library or an exported ABI.

Python retains cross-language case pairing, compiler matrices, test execution,
cross-language checksum checks, reports, and orchestration. The command replaces
only Goose-native measurement and thermal control. It does not discover C++ or
Rust programs, infer equivalent workloads, or replace `test/run_tests.py`.
Native here means an ahead-of-time executable: embedded TinyCC/JIT execution is
outside this command's initial scope.

Repository starting points:

* [Shared native harness](../../bench/shared_native/run.py): defaults of seven
  samples and two warmups; median, unscaled MAD, min/max, and raw samples.
  [Structural acceptance test](../../test/shared_benchmark_harness.py) requires
  at least five samples and one warmup. Its workloads currently print internal
  timing, work units, and checksums and run in separate processes.
* [Cross-language suite](../../bench/run_bench.py): `BENCH_N` source rewriting,
  two process warmups, best elapsed process time, maximum process RSS, and printed
  checksum lines. This is a different statistic and timing scope.
* [Suite rationale](../../bench/design.md): include construction and teardown
  when they are part of the workload; distinguish committed memory from reserved
  address space. No temperature gate was found in these two runners.
* [Language reference, globals](../reference.md#globals): global initializers may
  call functions, run in declaration order, and run imported files first.

## Invocation and discovery

Proposed commands (all syntax in this document is proposed unless already part
of Goose):

```sh
goose++ bench algorithms.goose
goose++ bench algorithms.goose --filter sum_generated --sizes small,medium,large \
  --samples 7 --warmups 2 --json results.json --csv results.csv
goose++ bench algorithms.goose --isolation process --temp-gate 55 --temp-ceiling 60
goose++ bench algorithms.goose --list --sizes small,medium,large
```

The default size is `medium`. `--sizes` accepts a nonempty, duplicate-free subset
of `small,medium,large`; execution uses that canonical order. `--filter` is a
repeatable exact qualified function key, not a label or regular expression.
No filter selects all benchmarks declared directly in the target file, in source
order. Imported benchmark declarations are checked but not auto-selected. An
unknown key or an empty selection is an error. `--list` checks and lists keys,
labels, size variants and signatures without compiling native code, initializing
globals, probing temperatures, or executing work. It can write the same JSON
format with `status: "listed"`, empty attempts, and null summaries.

Use the native build command's compiler selection, typed `--define`, C `-D`,
link options, diagnostic flags and optimization controls. Record effective
options, not just user overrides. Default Goose and native optimization are O2;
keep them separate in provenance. Reject JIT options. Build all selected variants
before measurement; never compile while collecting timings. No implicit remote
execution: if Python runs the command over SSH, the runner, sensor, and measured
process all run on that remote measurement host.

`main` is not required and is never called by `bench`. A generated entry point
initializes the program and dispatches the selected benchmark. `build` and `run`
retain their existing `main` behavior; an annotated function remains ordinarily
callable. `check` must accept a bench-only file, check each benchmark body as a
root, and not require a dummy `main`.

## Sample boundary, state and isolation

Default `--isolation reuse`: one child process per (function key, size, build
configuration), with untimed program initialization, warmups, then measurements.
No child is shared between different keys or sizes. Calls are serial; the body
may use workers, but must join them before returning. A parent supervisor owns
thermal sampling, timeout handling, output and artifacts. A private control
channel carries readiness, start/end timestamps and typed results; benchmark
stdout is never parsed as this channel.

The child's monotonic wall clock starts immediately before invoking the entry
and stops immediately after it returns, including stack restoration/local
cleanup. Exclude global initialization, parent/child messages, checksum encoding,
thermal waiting, process creation/exit, and report writing. Include CPU scheduling
interruptions, synchronization and I/O performed by the body. No overhead
subtraction and no automatic multiple-call batching: those would change the
sample contract. Very short bodies get a resolution warning; the tool does not
silently invent work. An empty/control benchmark may quantify the floor.

The generated entry must prevent the compiler from hoisting, memoizing, or
eliminating repeated calls. Keep an opaque separately compiled runner boundary
(no LTO across it), preserve the function call at that boundary, place compiler
barriers around timer reads, and consume each return in an observable checksum
sink after the stop timestamp. Allow ordinary optimization inside the workload.
A volatile result store alone does not prevent constant computation from moving
out of a loop. This is a code-generation requirement with assembly/regression
checks, not a promise that a checksum defeats every optimization.

Repeatability contract:

* Every call starts with logically equivalent inputs and performs equivalent
  work, with the same return value. Warmups and rejected samples are real calls;
  callers may not depend on an invocation number or acceptance status.
* Immutable fixtures, loaded files, allocated capacity, reusable pools, allocator
  caches, instruction/data caches and OS page cache may persist. Reuse measures
  steady-state execution, not a cold machine. Cache warmth is not reset by fiat.
* Mutable scratch may persist only if its logical state is restored for each
  call by the body, with reset cost inside the timer. A deterministic RNG is
  seeded locally or reset inside the body. Accumulating global counters, draining
  queues, consuming input streams, growing live allocations, or successively
  sorting an already-sorted fixture violate the contract unless the workload
  explicitly restores equivalent input. Equality of checksums alone is weaker
  than this contract.
* No surviving workers, borrows, open transient resources or background work
  created by a sample. Persistent resources created in setup are allowed if
  their observable state obeys the same rules. External input is stable for the
  run; a new process cannot restore files, remote services, or page cache.

Offer `--isolation process` in the first usable release. Each attempted warmup
or measured sample gets a newly executed child, fresh globals and one call;
do not fork a warmed child and inherit its state. Warmups use separate children
and warm executable/page caches, not the measured child's heap. Initialization
is still outside the function timer. A thermal retry also gets a new process.
Use this mode for destructive one-shot work, process-local foreign library state,
legacy migrations, or to diagnose a reuse discrepancy. It costs launches and
setup but preserves the one-call boundary. It is **not** old whole-process
latency: keep that metric in Python when startup is what is being studied.

The checker cannot prove semantic repeatability or absence of all external side
effects. Document the obligation, verify checksums, and provide process mode;
do not claim automatic reset, purity inference, or an untimed copy before each
sample. Memory high-water marks persist in reuse mode and must be labeled as
process metrics, not per-call peaks.

## Untimed setup without hooks

Use existing global initialization, with no fixture registry or lifecycle API:

```goose
let input = make_input(); // ordinary helper called once per child, untimed

bench "Walk prepared input" fn walk_prepared() -> i64 {
    var total: i64 = 0;
    for x in input { total += x; }
    total
}
```

`make_input` is a normal function containing the construction algorithm. Its
signature and name have no harness meaning. Straightforward benchmarks need
only the declaration and body. Setup-dependent benchmarks add only the data
construction they already need. Existing global mutability/reference rules
still apply; do not add privileged access to fixtures or worker globals.

Initialization order stays the language's existing order; there is no dependency
sort, lazy fixture discovery, or automatic cloning. All ordinary initializers
in the loaded program run, even when filtering one benchmark. Thus unrelated
large fixtures in one file increase setup time and RSS. Split independent
fixtures into separate entry files when necessary. Global setup must finish
before readiness; errors/timeouts there fail setup, not a timed sample.

Prepared read-only data can be reused. For sorting, clone/reset inside the body
(and measure it), or use process mode and sort a fresh global fixture once per
child. The latter measures sorting only but pays untimed setup for every call.
Report that choice; do not compare it to another language's build-and-sort row.
Global teardown is outside timing. Put lifetime costs inside the function when
construction and teardown are part of the algorithm under test.

Reject named setup/teardown hooks, argument-provider functions, `BenchContext`,
arrays of benchmark descriptors, and Python mappings from function to fixture.
Each recreates a second inventory and forces the author to register information
already present in source. No general per-sample untimed setup feature in v1:
process isolation provides a precise escape hatch without a hook language.

## Size variants without rewriting

Sizes are compile configurations, not function parameters or timed dispatch.
The command supplies the existing typed build constant `build::BENCH_SIZE` as a
string, once per selected size, and builds separate executables. The name is
reserved to the bench command for this purpose: `bench --define BENCH_SIZE=...`
is a duplicate-definition error. Ordinary `build`, `check`, `run` and dump
commands can supply it explicitly; they do not acquire an implicit default.

Source owns the actual size values through ordinary Goose expressions:

```goose
let N = if build::BENCH_SIZE == "small" { 1000000 }
        else { if build::BENCH_SIZE == "medium" { 16000000 }
               else { 128000000 } };

bench "Generate and sum" fn generate_sum() -> i64 {
    var total: i64 = 0;
    for i in N { total += i; }
    total
}
```

This is an ordinary initialized global, not a promise that an `if` initializer
qualifies as a fixed array extent. When a size must participate in type/layout
selection, use existing `const if` branches with constant extents in a helper
or the body. Do not extend constant evaluation as a hidden prerequisite.
Multiple dimensions (nodes, depth, passes) may depend on the same size string.
Sources that ignore the constant produce equivalent variants; the tool does
not pretend to infer a workload size or reject this legitimate control case.

The stable row key is `(function, size)` within a configuration; checksums must
match within a row, not across sizes. Default medium gives a runnable command;
`--sizes small,medium,large` supplies all three without editing a file. Arbitrary
user configuration still uses explicit `--define` (e.g. WORKERS), recorded in
provenance. Python may enumerate those matrices; v1 adds no parameter sweep DSL.
The numerical mapping appears once in Goose, beside the work. Python retains
cross-language size equivalence, but stops rewriting Goose constants. It must
verify that its C++/Rust size values match the source's documented mapping.

## Declaration and checker rules

Grammar addition: `bench StringLiteral FunctionDeclaration`, restricted in v1
to `bench "label" fn qualified_name() ... { ... }`. Recognize `bench` contextually
before a string, preserving existing identifiers elsewhere. The label must be a
nonempty literal, not concatenation, interpolation, a constant name or an
expression. Escape it normally in dumps and machine output; terminal output
escapes control characters rather than executing terminal escape sequences.

Require a top-level concrete function body, zero parameters (including defaulted
parameters), no generics, no overload set sharing its qualified key, no nested
function or method/implicit receiver, and no extern/export/threadfn/SIMD/inline/
checkfree/recursive modifiers on the entry in v1. Recursive or specialized work
can live in ordinary helpers. Disallow `main` as a bench key. Namespace-qualified
keys are permitted. Reject invalid combinations explicitly rather than silently
ignoring annotation. These narrow entry rules avoid ambiguous selection and
compiler-generated argument/setup policy; they do not restrict helpers.

Require at least one return component. Accept fixed-width signed/unsigned
8/16/32/64-bit integers, bool, and f32/f64, or a normal multiple return consisting
only of those scalars. Inferred result types are allowed after checking the
zero-argument root. No void, references, pointers, shared capabilities, strings,
arrays, structs, enums or arbitrary rendering. Multiple scalar results preserve
existing multi-line checksums without forcing authors to invent a collision-prone
hash. Helpers can reduce richer results to meaningful scalar checksums.

Compare ordered typed components exactly. Integers use exact values; bool uses
true/false. Floating results compare raw IEEE bits, including signed zero;
nonfinite floats fail (including even a repeatable NaN). No epsilon or locale
formatting. Deterministic numeric work is required; authors may explicitly
quantize nondeterministic floating calculations in their returned checksum,
but the report must not claim exact numerical equivalence beyond that result.
Types and component count cannot vary within a row. Compare warmups and rejected
thermal calls too, before accepting/retrying; mismatch always wins over retry.

The annotation is checked by `check`, `build`, `run`, and `bench`. `bench` makes
all target benchmark bodies semantic roots even if filtered out, so filtering
does not hide invalid declarations. Ordinary checking of imported declarations
still applies. Printing is not a protocol and cannot supply the checksum.
Capture and redirect child stdout/stderr to diagnostic logs; record their paths
and warn on emitted output (I/O in a timed body remains timed). Static rejection
of every transitive print or external side effect is not claimed.

## Sampling, temperature and termination

Use seven accepted measured samples and two accepted warmups by default.
`--samples N` requires N >= 5; `--warmups W` requires W >= 1. Warmups are gated,
checked and logged identically but excluded from time statistics. Stop exactly
at W accepted warmups followed by N accepted measurements. Never stop early
because variance looks good, silently increase a fast benchmark's call count,
or discard a slow statistical outlier. Fixed counts avoid selection bias;
users choose larger counts explicitly for noisy workloads.

On Linux, discover `/sys/class/hwmon/hwmon*/temp*_label == Tctl` and read its
corresponding `temp*_input` in millidegrees Celsius. Record chip `name`, resolved
device path, label and input path. Read all discovered CPU Tctl sensors (multiple
sockets): gating and ceilings use the maximum. Do not substitute GPU, ambient,
Tdie or an arbitrary first sensor. Allow repeatable `--temp-sensor PATH` overrides
only for readable inputs whose associated label is Tctl; record the restriction
to that sensor set. Host discovery and all reads happen on the executing host.

Defaults and overrides:

* `--temp-gate 60` Celsius; wait while any selected Tctl is strictly above it.
* `--temp-ceiling 65` Celsius; reject a call if any observed reading during its
  measurement window or immediate post-call reading is strictly above it.
  Require finite gate and ceiling with gate <= ceiling. The 5 C margin is an
  explicit operational default, not a claim about a CPU's throttle threshold.
* `--temp-poll-ms 50` positive; a parent monitor samples during each call.
  Gate polling while waiting is 1 second. Record actual maximum poll gap.
* `--gate-timeout 300` seconds per attempted call, `--sample-timeout 600` seconds
  per call, `--setup-timeout 600` seconds per child, `--max-retries 10` thermal
  retries per warmup/sample slot. Require positive timeouts and nonnegative retry
  count. Thus at most eleven calls can be tried for a slot by default.

For each attempt: initialize child if needed; obtain READY; read sensors until
all are <= gate; arm monitoring and release exactly one call; obtain end and
return; perform the immediate post-read; compare checksum; classify thermal
validity; accept or retry the same slot. Read immediately before every release,
including warmups and retries, even if the previous call ended cool. Synchronize
parent/child boundaries so pre/post readings bracket the timed call; a bracket
reading above ceiling conservatively rejects it. Polling runs outside the
workload process and adds no deliberate suspension to the sample. Once a call
starts it runs to completion even after a ceiling crossing; never SIGSTOP it,
sleep inside it, or split its elapsed duration. Timeout/cancellation kills the
child/process group and fails the run; that is an aborted attempt, not a sample.

Sensor sampling cannot prove absence of a sub-poll temperature spike; many hwmon
sensors also refresh more slowly than reads. Report **maximum observed Tctl**,
not a continuously verified physical ceiling. Pre/post readings still exist for
calls shorter than the polling interval. Monitor scheduling and sensor refresh
are limitations of this contract. Record polling gaps and read failures so
missing coverage is visible; a read failure invalidates the run, not just one
reading. A thermally rejected call leaves state behind in reuse mode; this is
why repeatability includes all attempts. Keep the process and retry after the
gate, rather than silently changing isolation or warmup policy.

If no Tctl is readable (including non-Linux platforms), default to a clear
preflight failure before running initializers or samples. An explicit
`--temperature off` permits an ungated run on a supported native host; mark it
`disabled`, retain the reason, use null temperatures, and print a prominent
`UNGATED` label. Never silently downgrade a gated run after sensor loss. There
is no synthetic temperature and no claim of equivalent thermal control on
other platforms. Successful ungated runs can be useful locally; the Python
publication policy may reject them.

Compilation/initialization can heat the machine; gate after initialization.
Run one workload child at a time, hold the shared-native benchmark lock on Linux
(`/tmp/goose-shared-native-benchmark.lock`, nonblocking), and fail if occupied.
Python must transfer responsibility for that lock when invoking `bench`, not
hold it and deadlock its child. No claim of exclusion against unrelated loads.
Record effective affinity; inherit it by default. Do not silently pin, change
CPU governors, grant priorities or manipulate clocks. The external suite owns
those experimental controls.

A checksum mismatch, crash, protocol error, timeout, sensor failure, or exhausted
thermal retries fails the run and stops subsequent rows. Preserve partial
attempts and null summaries on the failed row; previous completed rows remain
available with their statuses. Unstarted rows remain explicitly pending. Exit
0 for success/list, 2 for usage/compile/preflight failures, 1 for measurement
failure, 130 for interruption. Bound log size and validate private protocol
messages; a noisy child must not block the supervisor or masquerade as success.
