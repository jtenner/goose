# R8: unsigned literal branch joins

Status: correctness validation complete. **READY TO MEASURE.**

Branch: `fix/goose-r2-r8`.
Starting master: `67ad0726167292029f3dce9c28e370db48e625cc`, as required.
The starting worktree was clean. The supplied worktree initially pointed at
`3ef85aa33971632971c80665f4b3dca7d4131dbc`; the required branch was created
from current master before implementation. No other checkout was made.

The full manifest was read with `git show aeef7d0f:docs/goose-r2-verification-wave.md`.
The R8 report, checker, fixtures, and result records were read from
`ed8af27f455123512ceb675cacd3e9dafeb7316b` with `git show`.
Exact retained inputs are in [retained/](evidence/R8/retained/).
No sibling fix or sibling raw evidence was imported.

## Failure before the fix

The valid call is:

```goose
fn accept(n: u64) { print(n); }
fn main() {
    var c = true;
    accept(if c { 18446744073709551615 } else { 1 });
}
```

Both values fit the parameter. The language rule for literal branches in
`docs/goose_spec.md`, section 6.4, permits this adaptation.
On current master, check and run both exited 1 with empty stdout and
`branches have mismatched types: u64 vs i64`. Both retained controls passed
check and run. The binding control printed `18446744073709551615\n`;
the two-high-branch control printed `18446744073709551614\n`.

The exact reproduction command was:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 python3 docs/r2-fixes/evidence/R8/record.py baseline-reproduction mise exec clang@23.1.3 -- python3 docs/r2-fixes/evidence/R8/retained/check.py --goose build/goose-r8-baseline --evidence-dir docs/r2-fixes/evidence/R8/baseline-reproduction
```

[Command and status](evidence/R8/baseline-reproduction.json),
[stdout](evidence/R8/baseline-reproduction.stdout), and
[per-process results](evidence/R8/baseline-reproduction/results.json)
retain every compiler command, stdout, stderr, exit status, and input hash.
The checker exited 1: two expected regression failures and four passing controls.
The product diff was empty before these checks; see
[baseline-product-clean.json](evidence/R8/baseline-product-clean.json).
Commit `869ae109` checkpoints the failing-first evidence before product edits.

The final normal-layout fixtures were also checked on the unchanged baseline
binary. That focused run exited 1 with **14 passing checks and 17 expected failures**.
All failure names are below; each positive fixture has check `-O0`, run `-O0`,
and run `-O2` failures:

- `u64_literal_block.goose`: branch mismatch.
- `u64_literal_casts.goose`: branch mismatch.
- `u64_literal_conditionals.goose`: original, reversed, and nested branch mismatches.
- `u64_literal_numeric.goose`: branch mismatch before numeric use.
- `u64_branch_narrow_argument.goose`, check `-O0`: branch mismatch instead of the required argument range rejection.
- `u64_branch_negative_operand.goose`, check `-O0`: branch mismatch instead of the required negative-operand rejection.
- `u64_branch_signed_argument.goose`, check `-O0`: branch mismatch instead of the required signed-argument rejection.
- `u64_branch_signed_operand.goose`, check `-O0`: branch mismatch instead of the required full unsigned range diagnostic.
- `u64_branch_shift_narrow.goose`, check `-O0`: branch mismatch instead of rejection of the unsigned shift result at a narrow argument.

The loop, match, existing signed literal tests, and remaining rejection cases
are controls. The final nested negative control uses two high unsigned inner
branches, which are valid on baseline and fix. Its rejection therefore checks
the outer negative join without relying on an unrelated inner rejection.
[Final baseline records](evidence/R8/baseline-final-fixtures/results.json)
contain all 31 exact commands and reasons. The first focused snapshot has
13 passes and 16 expected failures, before three diagnostic expectations and
the cast fixture were corrected. Both snapshots are retained.

## Change and scope

`IntConsts` now has a full-range form that returns unsigned range metadata.
Its signed-only form keeps rejecting high unsigned values. Branch merging
compares unsigned bounds as unsigned, uses `u64` for a range above `i64.max`,
and retains the existing `uns` flag through valued breaks. A negative value
and a value above `i64.max` do not form one integer range.

`ConstsFit` uses the full bounds. Shared numeric checks do not read high
unsigned bounds as negative. Float conversion clears the integer unsigned
flag. Numeric equivalence includes range signedness. Errors and cast warnings
print unsigned bounds without a negative reinterpretation.

Only `src/ast.h`, `src/typecheck.h`, `src/typecheck_flow.h`, and
`src/typecheck_exprs.h` change in product source. The AST change is a comment;
no field is added. The numeric changes are required because the existing
branch metadata reaches operand adaptation, conversion, and cast checks.
There are no runtime, code generator, package, or platform-interface changes.

Six positive fixtures in `test/typing/u64_literal_*.goose` cover both branch
orders, both selected values, zero, both 64-bit boundaries, nested joins,
match, block, loop, typed branches, equality, wrapping addition, shift,
float conversion, and unsigned cast-warning bounds. Nine error fixtures
cover signed and narrow arguments, both negative branch orders, a nested
negative join, a negative numeric operand, a signed block argument, a signed numeric operand, and a narrow shift result.
`test/expected/` stores exact positive output. Existing signed literal and
negated-u64 tests remain in the focused checks.

The first fixed focused run had 23 passes and six test-expectation failures.
The three argument fixtures expected an internal range error, but the call
checker reports `argument 1: cannot pass u64 as ...`. Their final markers
require that exact reason. The first cast fixture had no typed destination,
so its cast decided the type and correctly produced no warning. The final
fixture has a typed parameter and requires the exact unsigned warning range.
These were test corrections; no product change was needed.

## Build and correctness

One build directory, `build`, and one build job were used. Both C and C++
were built with Clang 23.1.3 under process-scoped `mise exec clang@23.1.3`.
No global mise settings were changed. The build uses Release `-O3 -DNDEBUG -g0`,
Ninja, and no built-in native packages.

Mise initially exposed Clang 23 as `clang`, but resolved `clang++` to system
Clang 19. That initial build was interrupted, exit 130, and was not used for
correctness evidence. A cached compiler change then lost the C++ driver
settings, causing a missing-header error, exit 1. Another cached attempt
selected system GCC and failed to link mixed host/Conda library paths, exit 1.
A fresh configuration of the same directory fixed the setup. It uses the
installed Clang wrapper explicitly for both languages, with C++ driver mode,
`--gcc-toolchain=/usr`, and `--sysroot=/`. The checked fresh configure and
baseline build both exited 0. All failed setup commands and streams remain
under `evidence/R8/baseline-*` and are not classified as compiler defects.

The complete final configure command is in
[baseline-configure-fresh.json](evidence/R8/baseline-configure-fresh.json).
Both compiler identities are Clang 23.1.3 in its stdout and the retained CMake
cache. The baseline build, fixed build, and frozen build each exited 0.
Build stderr and stdout, including compiler warnings, are retained separately.

Baseline source revision: `67ad0726167292029f3dce9c28e370db48e625cc`.
Baseline executable SHA-256: `b5d8d1c77474f9c653069898918d1dfffd83079ef417206f08aa8c30c55ad2d5`.
The retained `build/goose-r8-baseline` is a byte copy of that verified binary,
kept only for exact baseline checks if the full suite reports a failure.

Frozen product and test source commit: `a40a2f876aea53b91e4f62eb2cdbb345d8a1cf23`.
Frozen tested executable: `build/goose`.
Frozen executable SHA-256: `9920ff1efe691c98647482fe7e704a49cfed6c779f1107d944297cbe2444ee95`.
[Baseline provenance](evidence/R8/baseline-provenance.json) and
[frozen provenance](evidence/R8/final-provenance.json) contain source trees,
changed-source hashes, empty product diffs at build identity capture, generated
version headers, configuration hashes, and exact build commands. The matching
CMake caches and command lists are adjacent to those records.

The retained reproduction passes **6/6** after the fix, exit 0.
The final focused set passes **31/31**, exit 0, including exact diagnostics
and warnings, plus output at Goose `-O0` and `-O2`.
See [fixed reproduction](evidence/R8/fixed-reproduction/results.json) and
[fixed focused checks](evidence/R8/fixed-final-fixtures/results.json).

The first full-suite run was stopped, exit -15, to add the direct unsigned
range-error and shift-range regressions before final validation. That run is
retained as `full-suite.*`; it is incomplete and is not counted as validation.
The final full suite uses the same normal invocation and is retained as
`full-suite-final.*`.

The final normal full suite exited **0**, with **5,100 reported checks passing**
and `all tests passed`. Its exact command was:

```sh
CMAKE_BUILD_PARALLEL_LEVEL=1 PYTHONUNBUFFERED=1 python3 docs/r2-fixes/evidence/R8/record.py full-suite-final mise exec clang@23.1.3 -- python3 test/run_tests.py --exe build/goose -j1
```

[Command, environment, and status](evidence/R8/full-suite-final.json),
[full stdout](evidence/R8/full-suite-final.stdout),
[full stderr](evidence/R8/full-suite-final.stderr), and
[section counts and skips](evidence/R8/full-suite-summary.json) are retained.
The full-suite stderr file is empty. The normal baseline profile used GCC
14.2.0 for native C, Clang 23.1.3 for its Clang checks, and TinyCC for JIT.
The host was Linux x86-64.

The suite reported these skip groups: 31 native-layer/GPU fixtures, 45 JIT
fixtures, two JIT samples, five native-layer/GPU samples, huge-page support,
and the Windows-only commit-limit check. These are skips, not passing runs.
No remaining full-suite failure names exist. No failure was classified as
pre-existing without proof; none required a baseline full-suite recheck.

After the full suite, the same final compiler passed the retained **6/6** and
focused **31/31** checks again. The executable hash remained unchanged, and
product plus test sources still matched the frozen commit.
[Final validation](evidence/R8/final-validation.json),
[final reproduction](evidence/R8/final-reproduction/results.json),
[final focused checks](evidence/R8/final-focused/results.json), and
[post-validation provenance](evidence/R8/post-validation-provenance.json)
record these checks. All needed source, tests, reports, and raw evidence are
retained on this branch. The final handoff gives its complete head SHA.

## Cost and measurement handoff

Touched performance paths are `MergeVals`, `CheckBreak`, `ConstsFit`, and
numeric adaptation/equivalence/conversion. Shared callers include `if`, match,
block/loop breaks, call argument selection, and numeric/cast checks. The
signed-only helper also serves literal-array and flexible-integer inference;
it still rejects unsigned ranges, so those consumers cannot read unsigned
bounds as negative signed bounds.

The fix adds fixed-cost flag tests and signed/unsigned bound comparisons.
It adds no `Val` fields, container, heap allocation, data copy, or AST walk.
It does not add a loop or work proportional to branch size. Diagnostics keep
the existing string construction pattern and format unsigned bounds only on
the diagnostic path. Newly admitted high unsigned joins use the existing
`RelyOnNamed` rule. When a named constant is present, that existing rule follows
its dependency chain and may use its existing use-tracking storage; this cost
can scale with dependency depth and is required to retain literal provenance.
No allocation, runtime, memory, code-size, or compile-time gain is claimed.

**READY TO MEASURE.** No separate timing or benchmark workloads were run, and no measurement
lease was used. Normal functional scripts in the full suite were correctness work. Proposed workloads for the coordinator's single global lease:

1. Repeated typechecking of accepted signed literal joins, using the existing
   `literal_conditionals` cases and a larger generated copy, to check common-path cost.
2. Accepted high/high unsigned joins and typed-u64 binding controls on both
   revisions, including nested match and break cases. These provide comparable
   successful work on baseline and fix.
3. Representative compiler inputs with many joins and numeric calls. Record
   end-to-end check time, peak memory, allocation counts where available, and
   compiler code size for the exact baseline and frozen build configuration.
4. The newly valid high/small argument and nested cases as correctness gates.
   A rejected baseline run is not a successful-work performance comparison.

A clear measured loss parks the fix. Measurement remains with the coordinator.
No PR, push, master landing, upstream filing, independent review, extra agent,
or Claude invocation was made.
