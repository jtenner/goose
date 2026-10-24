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
cleanup. If generated calling conventions place that cleanup in the caller,
the timed bridge includes it before reading the stop clock. Exclude global initialization, parent/child messages, checksum encoding,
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
Retain up to 1 MiB per child stream, drain excess bytes and mark truncation.
After the final call, require clean child shutdown within the sample timeout;
abnormal exit or teardown failure invalidates the row even if its checksums
agreed. Shutdown time is not added to function time.

## Statistics and memory

For accepted measured elapsed seconds x[1..N], report count, median, unscaled
median absolute deviation `median(abs(x - median(x)))`, MAD percent
`100 * MAD / median`, minimum and maximum. For even N, median averages the two
middle values, including for MAD. Derive seconds from integer monotonic elapsed
nanoseconds. A nonpositive elapsed interval is an invalid measurement and fails
with a clock-resolution diagnostic, not a fake zero or infinite throughput.
Keep every attempt, including excluded warmups and thermal rejections. Do not
report a best-of-N headline, standard error, confidence interval, p95 or p99 from
seven observations. No assertion that five samples are statistically sufficient
for every workload; they are the minimum harness contract.

The benchmark returns its checksum, not a work-count structure. The command
reports seconds per call, not ns/op or units/s. Python knows suite work units
and may derive per-accepted-sample rates `units / seconds` and latencies
`seconds * 1e9 / units`, then aggregate each distribution as in the shared native
harness. Do not derive median throughput by inverting median time for even N.
Do not add mandatory workload metadata to every declaration just for reporting.

On Linux record kernel process peak RSS, normalized to bytes (getrusage/wait4
KiB multiplied by 1024), both at each completed call and at child exit. It
includes runtime and global fixtures. In reuse mode a call's reading is a
cumulative process high-water mark, not that call's incremental allocation or
peak. A row's `process_peak_rss_bytes` is the maximum final child high-water
mark over all its children, including warmups and thermal retries. Never
subtract setup RSS from a high-water mark. Return null with a reason if an
accurate native process-peak metric is unavailable. Parent/monitor/compiler
memory is excluded. This is resident memory, not reserved virtual memory and
not exact committed/payload bytes; no payload estimate is invented. For
independent per-call process peaks use process mode, still including setup.

## Human output and stable artifacts

Stdout is always a human table, one row per function/size: key, label, size,
isolation, accepted count, median ms, MAD %, min ms, max ms, maximum observed
Tctl C, thermal rejection count, process peak MiB, checksum and status. Print
units in headings, `n/a` for unavailable values, `UNGATED` for disabled thermal
control, and an explicit note that RSS is process lifetime. Long labels and
checksums may be visually truncated; files retain the complete data. A heading
identifies source, compiler/configuration, warmup count, gate and ceiling.
Failed/pending rows show statuses rather than invented numbers. Progress,
thermal waits and compiler/child diagnostics go to stderr. `--json PATH` and
`--csv PATH` write files, not alternate stdout protocols; `-` is not a file
option in v1.

Write UTF-8, locale-independent artifacts by temporary file plus atomic rename.
After each completed attempt checkpoint JSON when requested; finalize artifacts
on normal success, failure or handled interruption. A crash/SIGKILL can leave
only the last checkpoint. Do not promise recoverability before parsing the CLI
and output paths. CSV is written/finalized from the same in-memory records as
JSON; multi-file updates are not one atomic transaction. Match artifacts by
`run_id`. Incomplete runs must not be published as successful measurements.
The Python adapter should request JSON, the authoritative full artifact.

### JSON schema v1

The following is the exhaustive v1 field inventory, with types and semantics.
All fields listed are present; nullability is stated. No JSON NaN/Infinity.
Object field order is irrelevant; array order is meaningful. Consumers reject
unknown schema versions and tolerate unknown fields added within version 1.
Counts are nonnegative JSON integers. Elapsed nanoseconds are decimal strings
to preserve precision in common JSON clients; seconds are finite JSON numbers.
Checksum integer values are also strings, even when small. Paths are strings;
hashes are lowercase SHA-256 hex. Timestamps are UTC RFC 3339 strings.

Top-level object:

* `schema_version`: integer 1.
* `run_id`: unique UUID string, shared with CSV and log names.
* `status`: `running`, `ok`, `listed`, `failed`, or `interrupted`.
* `started_at`, `finished_at`: timestamps; finished is null while running.
* `source`: object with `path` (target's absolute path), `sha256` (target bytes),
  `files` (array of `{path, sha256}` for target, imported source and embedded
  input files used at compile time), `git_commit` (string or null), and
  `git_dirty` (bool or null, covers recorded source inputs, including untracked
  inputs). Runtime fixture files are the author's reproducibility obligation;
  there is no automatic transitive filesystem tracing.
* `host`: object with `os`, `kernel`, `architecture`, `cpu_model` (strings),
  `logical_cpus` (integer), `affinity` (array of effective CPU IDs or null),
  `clock` (monotonic clock identifier string), `clock_resolution_ns` (decimal
  string), and `memory_metric` (`linux_process_peak_rss` or `unavailable`).
* `toolchain`: object with `goose` and `cc`, each an object containing `path`,
  `sha256`, and `version` strings. Capture versions and hash actual binaries,
  not just invocation names; include selected compiler wrapper in flags when
  applicable. `cc` is null for listing/preflight before selection.
* `configurations`: array of configuration objects described below.
* `policy`: object with `samples` and `warmups` (requested accepted counts),
  `isolation` (`reuse` or `process`), `setup_timeout_seconds`,
  `sample_timeout_seconds`, `gate_timeout_seconds` (numbers), `max_retries`
  (integer per slot), and `thermal` (object below).
* `results`: array of row objects, in function source order then canonical size
  order. Configurations are included in each row's identity.
* `error`: null or `{code, message}` strings explaining the run-level failure.
  Codes: `usage`, `compile`, `selection`, `sensor`, `lock`, `setup`, `timeout`,
  `checksum`, `child_exit`, `protocol`, `thermal_retries`, `clock`, `io`,
  `interrupted`. A row may provide a more local copy of the same error.

Configuration object:

* `id`: SHA-256 of canonical JSON (sorted keys, compact UTF-8 encoding) of the
  effective configuration fields `size`, `definitions`, `goose_flags`,
  `native_flags`, plus toolchain executable hashes and recorded source hashes
  sorted by path. This is a configuration fingerprint, not a portable cache
  key across different absolute paths. During listing, use JSON null for an
  unselected C compiler hash; listing IDs must not be used as execution cache
  keys. Do not emit configurations whose source/option resolution failed.
* `size`: `small`, `medium`, or `large`.
* `definitions`: array sorted by name, each `{name, type, value}` with string
  type (`bool`, `i64`, `u64`, `string`); value is bool for bool, decimal string
  for integers, decoded string for strings. Includes `BENCH_SIZE`.
* `goose_flags`, `native_flags`: arrays of effective option strings in order,
  including optimization, checks, C macros, link options and backend choice.
* `executable_sha256`, `generated_c_sha256`: strings or null when not built.
  Hash immutable artifacts actually executed; never reuse a stale binary after
  a failed build. Check input/toolchain hashes have not changed during build.

Thermal policy object:

* `mode`: `required` or `disabled`.
* `reason`: null in normal required mode; diagnostic string on unavailable
  sensor or explicit disable (including whether discovery was skipped).
* `gate_c`, `ceiling_c`: finite numbers, retained even when disabled as requested
  settings; they are not enforced then.
* `poll_interval_ms`: requested number for active monitoring.
* `sensors`: array of `{id, chip, device_path, label, input_path}` strings;
  `label` is `Tctl`, `id` is the resolved input path. Empty when disabled or
  discovery failed. IDs are unique for the run, not stable hardware serials.

Result row:

* `key`, `label`: qualified function name and decoded label strings.
* `source_line`: 1-based declaration line integer in target file.
* `size`, `configuration_id`: variant name and configuration fingerprint.
* `status`: `pending`, `running`, `ok`, `listed`, `failed`, or `interrupted`.
* `isolation`: effective mode, repeated for standalone row consumers.
* `checksum`: null until the first completed call; otherwise a checksum object
  defined below. This is the expected checksum for all subsequent calls.
* `accepted_warmups`, `accepted_samples`, `thermal_rejections`: counts so far.
* `attempts`: array in execution order, defined below. Includes all warmups and
  rejections; no filtering needed to audit decisions.
* `summary`: null unless the row is complete and successful; otherwise
  `{median_seconds, seconds_mad, seconds_mad_percent, seconds_min, seconds_max}`,
  all numbers computed only over accepted measured calls.
* `temperature_max_observed_c`: number or null; maximum of this row's recorded
  bracket/in-call readings over all attempts (excluding gate wait readings).
* `process_peak_rss_bytes`: integer or null, lifetime maximum defined above.
* `memory_unavailable_reason`: string when RSS unavailable, otherwise null.
* `children`: array of `{id, exit_code, signal, process_peak_rss_bytes,
  stdout_path, stderr_path, logs_truncated}`. ID is a run-local integer; exit
  code and signal are integers or null before exit/when inapplicable; RSS is
  integer or null. Log paths are strings (empty logs still get files);
  `logs_truncated` is bool. Reuse normally has one child; process mode has one
  per attempt. Setup failures can leave a child without a timed attempt.
* `error`: null or `{code, message}` using the run error vocabulary.

Attempt object:

* `index`: 1-based attempt sequence within the row.
* `phase`: `warmup` or `measure`.
* `slot`: 1-based accepted-slot target within phase. Retries keep the same slot.
* `retry`: zero-based retry number for that slot.
* `child_id`: matching child record ID.
* `status`: `accepted`, `thermal_rejected`, `failed`, or `interrupted`.
* `elapsed_ns`: decimal string or null if no complete timed call; `seconds`:
  finite number derived from it or null.
* `checksum`: the observed typed checksum object, or null if no result. Retain
  the disagreeing value on failure rather than overwriting the row baseline.
* `gate_wait_seconds`: number for total wait before this attempt, including
  time spent discovering that the gate timed out.
* `temperature_before_c`, `temperature_after_c`, `temperature_max_observed_c`:
  numbers or null, maxima across the selected sensors at the corresponding
  reading(s). Null when disabled or no valid reading exists.
* `temperature_reads`: array of `{sensor_id, offset_ns, c}`. Offset is a signed
  decimal nanosecond string relative to the child's timer start using the same
  host clock; pre-read may be negative and post-read after elapsed_ns. `c` is
  a number. Store bracket/in-call reads, not every gate-wait poll. Empty when
  no call starts or temperature is disabled. Sensor failure is an error, not
  a fabricated read. Gate timeout explanation goes into `error`.
* `temperature_max_poll_gap_ms`: number or null; largest adjacent read gap per
  sensor including the bracketing endpoints. At least pre/post reads are
  required for every completed gated attempt.
* `process_peak_rss_bytes`: child's cumulative high-water reading at completion,
  integer or null; not a per-call peak in reuse mode.
* `error`: null or `{code, message}`. Thermal rejection uses null error and
  its status; exhaustion fails the row with `thermal_retries`.

Checksum object is `{components: [...]}`. Each ordered component is
`{type, value}`: `type` is one accepted scalar type. `value` is a decimal string
without leading zeros for integers (negative signed values have `-`), a JSON
boolean for bool, or a fixed-width lowercase IEEE hex string for floats
(`0x` plus 8 digits for f32 or 16 for f64, numerical bit order independent of
host endianness). An observed nonfinite float may be recorded as its hex bits
on the failed attempt; it can never yield an `ok` row. Example:

```json
{"components":[{"type":"i64","value":"16000000"},
               {"type":"u64","value":"18446744073709551615"},
               {"type":"f64","value":"0x3ff0000000000000"}]}
```

### CSV schema v1

`--csv results.csv` produces a summary file at that path and raw attempts at
`results.samples.csv` (insert `.samples` before the last extension; append it
if none). Use RFC 4180 quoting, header row, comma separator, UTF-8, decimal dot,
and empty cells for null. Booleans are lowercase `true`/`false`; JSON cells are
compact JSON with CSV escaping. Integer checksum strings stay inside JSON
cells; spreadsheet numeric inference must not corrupt them. Each summary row
represents one selected result, including failures and pending/listed rows.

Summary columns, in exact order:

```text
schema_version,run_id,key,label,source_path,source_sha256,source_line,size,configuration_id,isolation,status,thermal_mode,gate_c,ceiling_c,warmups_requested,samples_requested,accepted_warmups,accepted_samples,thermal_rejections,median_seconds,seconds_mad,seconds_mad_percent,seconds_min,seconds_max,temperature_max_observed_c,process_peak_rss_bytes,memory_unavailable_reason,checksum_json,error_code,error_message
```

All names map directly to the JSON definitions: source fields from `source`,
requests from `policy`, thermal fields from `policy.thermal`, statistics from
`row.summary`, other measurement fields from the row. `checksum_json` is the
entire checksum object; error columns flatten row error, falling back to the
run error for pending rows. Null summary produces empty statistic cells.

Raw attempt columns, in exact order:

```text
schema_version,run_id,key,size,configuration_id,index,phase,slot,retry,child_id,status,elapsed_ns,seconds,gate_wait_seconds,temperature_before_c,temperature_after_c,temperature_max_observed_c,temperature_max_poll_gap_ms,process_peak_rss_bytes,checksum_json,error_code,error_message
```

These map directly to the attempt; identifying fields come from its parent row
and run. There is no row for an attempt that never occurred. Full sensor traces,
child logs and toolchain provenance remain in JSON; CSV is an analysis/export
projection, not a replacement for the full reproducibility record. A CSV-only
consumer can compute timing distributions, identify exclusions, and join
summary to attempts by `(run_id, configuration_id, key)`.

## Python integration and migration

Add a narrow adapter for native Goose rows, leaving suite orchestration intact.
It invokes one file/key/size at a time when cross-language alternating order is
needed, requests JSON, validates schema and successful status, and verifies
configuration, minimum counts, thermal policy and checksum before publishing.
A single bench invocation collects a whole row; it cannot interleave foreign
samples between its calls. Existing shared-native per-sample language
alternation therefore cannot be preserved transparently. Initially alternate
whole row blocks across repeated experiments, document that change, and retain
the existing runner for studies requiring exact per-sample pairing. Do not add
an interactive one-sample API that bypasses the minimum counts just for that
migration. Experiments must identify their ordering policy.

For `bench/run_bench.py`, map `ok` from a successful complete row,
`ms = 1000 * median_seconds`, `peak = process_peak_rss_bytes` (nullable), and
retain structured checksum/components plus all new measurement metadata.
The current report helpers expect byte RSS. Extend the adapter/report for null
RSS and status handling instead of using zero. Do not simply drop new records
into the old state file and retain its best-time prose: version the Python state
format, include `statistic=median`, `timing_scope=function`, isolation and thermal
policy in comparisons/cache identity, and invalidate or segregate historical
cells/geomeans. Native flags, source hashes, size and function key must also
match before reusing a result.

For the shared native harness map accepted attempts to its `samples` list,
`seconds` and its existing aggregate fields. Python supplies scenario units,
workers and case metadata, derives the rate/latency distributions, and converts
byte RSS to the existing `process_peak_rss_kib` if that interface is retained.
It still checks C versus Goose checksums. An internal Goose consistency check
cannot certify a C result or choose equivalent floating formatting. The
cross-language suite compares decoded typed values under an explicit case
rule, not raw JSON to old stdout. Integer and bool print lines convert exactly;
floating/mixed legacy outputs need an audited per-case mapping. Do not silently
concatenate several return values into a lossy single checksum.

This command can adopt median without rewriting the foreign stopwatch in this
task. However a function-only median Goose row versus a best whole-process
foreign row is not an equivalent timing scope/statistic. Keep it visibly labeled
and exclude it from headline speedup ratios until the external harness collects
compatible samples and boundaries, or retain legacy Goose rows for that
comparison. Merely using process mode does not fix this mismatch. The Python
harness remains responsible for making the cross-language experiment fair.

Existing `main`/print programs keep working unchanged with `build`/`run` and
legacy Python paths. `bench` on such a file fails with “no benchmarks declared”
and migration guidance; it never silently times `main`, parses prints, or
rewrites source. Migrate one program at a time:

1. Rename the work entry to a stable key, add `bench "label"`, and return the
   former checksum values in order. Keep real algorithmic loops; remove timing
   repetition and print protocol. For `bench/goose/sum.goose`, preserve both
   `data.len` and `total` as two scalar returns and leave construction inside
   the function to preserve its existing work scope. Its eight algorithmic
   passes are part of the workload, not harness repetitions.
2. Replace the Goose `BENCH_N` rewrite point with the in-source size mapping.
   Audit numerical equivalence with Python's other-language values.
3. Identify globals/pools, RNGs and external resources changed by the entry.
   Start uncertain legacy cases in process mode. Adopt reuse only after a state
   audit and repeated-call validation; matching output by itself is insufficient.
4. Optionally retain a small ordinary `main` that calls the function and prints
   its results for old scripts. It is a compatibility wrapper, not required
   benchmark boilerplate; the measured entry never prints a protocol.
5. Migrate shared-native programs by moving existing dispatch/settings into
   source/build configuration and returning checksums. Their internal stopwatch
   must be removed from the measured path. Keep C baselines and Python test/
   report machinery. Migrate foreign vendored suites only when explicitly
   maintained; annotation support does not require a mass source rewrite.

## Compiler and tooling cost surface

This is more than a CLI alias. Keep language support and native measurement
in separable layers, with these concrete responsibilities:

* **Parser/AST (bounded but cross-cutting).** In `src/parser.h` recognize the
  contextual prefix in declaration lookahead, dispatch and error recovery, then
  reuse function parsing. Store label, source span and annotation presence in
  `SFunction` (`src/ast.h`), including cloning/lifetime considerations. Enforce
  top-level placement and modifier diagnostics; test comments, escaped labels,
  qualified names, malformed declarations and recovery into the next function.
  Do not globally reserve the identifier. No new body AST or fixture DSL.
* **Checker (moderate).** In the typecheck layers validate unambiguous keys,
  signature and result types, force concrete zero-argument checking roots, and
  accommodate bench-only `check` without changing normal executable main
  requirements. Validate annotation even on otherwise unused functions. Keep
  namespace/import behavior and diagnostics consistent. Body effects and
  repeatability are documentation/runtime checks, not a new effect system.
* **Dump/roundtrip (small implementation, important compatibility).**
  `src/dump.h` must preserve prefix, string escaping, placement and ordinary
  signature. `src/main.cpp`'s `CheckRoundtrip` reparses the dump: add fixtures
  proving label/key survival and identical second dump, with build definitions
  supplied consistently. A formatter/dump that drops `bench` changes the program.
  Check doc-comment association and `--dump-docs` output too.
* **CLI and entry/codegen (substantial).** `src/main.cpp`, native build/toolchain
  paths and `src/codegen.h` need command options, selection, alternative roots,
  synthesized entry, ordinary global initialization, scalar/multiple-result
  bridge, and private supervisor protocol. Existing global/data-stack planning
  must work without user main. Build the opaque runner separately and disable
  cross-boundary LTO; native optimizations remain enabled in workload C. This
  calls for explicit tests of return cleanup and anti-hoisting, not just syntax.
* **Supervisor/reporting (largest new surface).** Native launch/control, child
  clocks, hwmon discovery/polling, error/timeout cleanup, bounded logs, checksums,
  retry accounting, hashing, lock handling, RSS, JSON/CSV and interruption-safe
  artifacts. Keep platform-specific sensor/RSS/process code behind adapters.
  Linux x86-64 is the initial execution validation target; do not imply that
  Windows/macOS, embedded TinyCC or other architectures are already verified.
* **Language specification and reference (required).** Add grammar and metadata
  semantics to `docs/goose_spec.md`, user examples/signatures to
  `docs/reference.md`, generated constant behavior to
  `docs/compiler-definitions.md`, and command/help documentation. State main
  behavior, exact checksum encoding, timing boundary and limited static
  guarantees. Version the artifact contract separately from language grammar.
* **Goose-in-Goose (independent, not free).** The fixture in
  `test/goose_in_goose/` is explicitly a subset compiler, not a promised
  feature-complete second implementation ([README](../../test/goose_in_goose/README.md)).
  Its `lexer.goose`, `parser.goose`, `model.goose`, `checker.goose` and rendering/
  emission paths need deliberate annotation recognition, storage, checks and
  preservation where supported. Follow its clean-room policy: derive behavior
  from updated spec and black-box tests, not copying C++ implementation. Re-run
  the stage 1/2/3 fixed-point regression after changes. A native bench command
  there additionally needs `command.goose`/`driver.goose` entry handling and
  `platform.goose`/`runtime.goose` host support; that is a separate substantial
  milestone. Initial parity target is parse/check of supported annotated
  functions and unchanged ordinary emission; explicitly reject unsupported
  `bench` execution until implemented. Do not claim CLI parity because syntax
  parses, and do not silently erase annotations in source rendering.
* **Other consumers (audit).** Syntax highlighting, LSP declaration spans,
  symbol listings, documentation and diagnostics should treat `bench` as
  metadata on the same function symbol. No second function identity. Existing
  compiler definitions and conditional compilation should be reused rather
  than forked into a benchmark-specific evaluator.

## Recommended build order and acceptance gates

1. Land/review this contract and versioned artifact examples first. Agree on
   Python comparison boundaries before publishing any new speedup ratios.
2. Implement parser/AST/checker/dump/spec support and benchmark discovery/listing,
   including bench-only check. Test valid declarations and rejected signatures,
   ambiguous keys, import selection, invalid filtered bodies, inferred and
   multiple returns, and roundtrip with escaped labels. No timing needed.
3. Build the native single-call bridge and independent supervisor skeleton.
   Verify global setup is untimed, local cleanup is timed, result types/bits
   survive, no user main runs, and optimization cannot collapse calls. Add reuse
   and process modes together; fixture tests demonstrate mutable-state failures,
   fresh initialization and checksum failure on warmups and thermal retries.
4. Add the thermal state machine with a fake sensor/clock/process transport for
   deterministic acceptance tests: pre-gate wait, exact threshold equality,
   multiple sockets, mid-call crossing without suspension, retry limits, sensor
   disappearance, absent sensor, explicit disable, short calls and cancellation.
   Follow with an explicitly coordinated Linux hwmon smoke run; normal compiler
   tests must not require a hot CPU or live performance measurements.
5. Implement exact statistics, RSS labeling, provenance and atomic JSON/CSV
   checkpoints. Test aggregation against the shared harness's synthetic
   `[1,2,3,4,100]` case (median 3, MAD 1, min 1, max 100), even counts, large u64,
   float bits, partial failures, escaping and nulls. Roundtrip the artifacts
   through a Python adapter; zero/negative durations and incomplete runs fail.
6. Migrate a minimal scalar benchmark and one setup-heavy/stateful benchmark,
   verify size/checksum equivalence and inspect measurements in both isolation
   modes. Update Python state/report labeling before expanding migration.
   Run required compiler and bootstrap regressions; coordinate real timing
   separately from correctness tests. Native execution parity in Goose-in-Goose
   and extra sensor/platform adapters follow as separately scoped work.

Release the usable command only when fresh-process fallback, required/default
thermal gating, bounded failures, checksum checking and raw artifact retention
are present. A parser-only milestone is language support, not a trustworthy
benchmark runner. Remaining experimental limits are explicit: polling misses
unobserved spikes, checksums do not prove equivalent work, globals can inflate
fixture RSS, and neither isolation mode guarantees a cold machine.
