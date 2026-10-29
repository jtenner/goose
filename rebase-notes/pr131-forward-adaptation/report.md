# PR 131 forward_adaptation diagnosis

No changes to the PR branch and no publication. Results below use the CI source state.

CI run: https://github.com/aardappel/goose/actions/runs/40678766487

The checkout log identifies merge 295760f of head
6245bbdc7c1723e7a7a13e8b6c73b80969929847 into master
cce94b919d27458856ae2685974049eac78debcf. The head differs from that
master by two commits: 4c1b0f55 (regression fixture) and 6245bbdc
(the single-line Return guard in src/optimize_reassoc.h).

Source snapshots were extracted with git archive into
/tmp/goose-pr131-diagnosis/{base,pr131}; the PR branch was not checked out
or edited. Current upstream master has advanced to c47437bb; the CI base
above is used to reproduce the reported state.

CI used Clang 18.1.3. The sanitize test profile generates this fixture
with Goose -O2 and compiles its C with Clang -O1 plus ASan/UBSan,
not native C -O2 (test/run_tests.py build_options).

## Reproduction commands

```sh
git fetch upstream master
git fetch origin pr/f1-reassoc-discarded
mkdir -p /tmp/goose-pr131-diagnosis/{base,pr131}
git archive cce94b919 | tar -x -C /tmp/goose-pr131-diagnosis/base
git archive 6245bbdc | tar -x -C /tmp/goose-pr131-diagnosis/pr131
CC=/usr/bin/clang-18 CXX=/usr/bin/clang++-18 cmake \
  -S /tmp/goose-pr131-diagnosis/pr131 \
  -B /tmp/goose-pr131-diagnosis/pr131/build18 \
  -DCMAKE_BUILD_TYPE=Debug \
  '-DCMAKE_CXX_FLAGS=-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all'
cmake --build /tmp/goose-pr131-diagnosis/pr131/build18 --parallel 2
python3 rebase-notes/pr131-forward-adaptation/reproduce.py
```

Local environment: Linux x86-64, Debian Clang 18.1.8, CMake 4.4.4,
Python 3.13. The initial PATH clang shim was unconfigured; an attempt
with the installed Clang 23 distribution failed its CMake link probe
(missing libstdc++). Neither attempt produced a compiler. Clang 18 was
installed and the successful build used the exact CI CMake flags above.
CI's Clang patch release was 18.1.3; the local patch release is different.
No gfx/physics builtin packages were enabled. Build/configuration logs are
included beside this report.

The harness generates C with Goose --stats -O2, uses scripts/toolchain.py's
GooseRuntime and CC.compile, and applies SANITIZER_FLAGS:
-fsanitize=address,undefined -fno-sanitize=alignment
-fno-sanitize-recover=all -fno-omit-frame-pointer -g.
The runtime and generated program are compiled at native -O1, with
-pthread -lm -ldl. ASAN_OPTIONS=detect_leaks=1:halt_on_error=1,
UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1, and the repository's
LeakSanitizer suppression file are enabled. Every repetition is a new
program process. This is a focused expected-output check, not a full-suite
run or the suite's multi-program executable batching.

## Initial PR-head results

| Goose optimization | Native C optimization | GS_DEBUG | Runs | Golden matches | Mismatches |
| --- | --- | --- | ---: | ---: | ---: |
| -O2 | -O1 | off | 100 | 56 | 44 |
| -O2 | -O1 | on | 10 | 5 | 5 |
| -O0 | -O1 | off | 10 | 5 | 5 |
| -O2 | -O2 | off | 10 | 7 | 3 |

All 130 processes exited zero with empty stderr. Each configuration
produced two distinct outputs. Goose -O2 reports **0 reassociated**
(see O2.compiler.log); parse and typecheck pass. One C generation and one
native compilation were done per row; repetition counts are executions,
not independent compiler builds. No output normalization was needed:
successes match the full golden text byte for byte.

## Full output evidence

The following files contain every line, including the final newline:

- expected.out: full golden output, identical to test/expected/forward_adaptation.out.
- ci-actual.out: full actual output from the raw CI log.
- local-actual.out: full actual output from a failing local -O2 run.
- ci.diff and local.diff: complete unified diffs (no omitted hunks).

The raw CI log does contain got/want blocks immediately before the failure
summary, contrary to the supplied premise. They were retrieved read-only
with gh run view 40678766487 --repo aardappel/goose --log.

## Unpatched-base control

Before the control build, the instrumented F1 compiler was saved as
/tmp/goose-pr131-diagnosis/pr131-goose. The only changed compiler source
was then restored to the CI base and rebuilt with the same configuration:

```sh
git show cce94b919:src/optimize_reassoc.h > /tmp/goose-pr131-diagnosis/pr131/src/optimize_reassoc.h
cmake --build /tmp/goose-pr131-diagnosis/pr131/build18 --parallel 2
python3 rebase-notes/pr131-forward-adaptation/reproduce.py \
  /tmp/goose-pr131-diagnosis/pr131 \
  /tmp/goose-pr131-diagnosis/pr131/build18/goose \
  /tmp/goose-pr131-diagnosis/base-results
diff -qr /tmp/goose-pr131-diagnosis/base/src /tmp/goose-pr131-diagnosis/pr131/src
cmp /tmp/goose-pr131-diagnosis/results/O2.c /tmp/goose-pr131-diagnosis/base-results/O2.c
```

Both diff/cmp exited zero without output. The retained additional F1 test
files are not compiler sources and are not inputs to this focused check.
The control therefore uses exactly the CI master's compiler source.

| Goose optimization | Native C optimization | GS_DEBUG | Runs | Golden matches | Mismatches |
| --- | --- | --- | ---: | ---: | ---: |
| -O2 | -O1 | off | 100 | 49 | 51 |
| -O2 | -O1 | on | 10 | 5 | 5 |
| -O0 | -O1 | off | 10 | 6 | 4 |
| -O2 | -O2 | off | 10 | 4 | 6 |

All 130 control processes exited zero with empty stderr, and each row had
two distinct outputs. See base-summary.json, base-O2.compiler.log and
base-actual.out. Across PR and base, 260 program processes were run.
Both Goose -O2 generated C files have SHA-256:

```
96eb0ad87fefb108e4e33e826821cc2ec72bbbb3c200046d0b467d0f406e4662
```

## Verdict

**Pre-existing intermittent failure, unrelated to F1.**

None of the three supplied verdicts fits the measured results: this is
incorrect output (excluding A), it also occurs without F1 with identical
generated C (excluding B), and it reproduces locally (excluding C).
Selecting one would misstate the evidence. No golden output update is
justified. The unchanged expected values 3 and 9 are correct.

The failing CI run alone made this look PR-specific. Passing master runs
do not exclude the failure: the same local base executable both passes
and fails across separate processes. Local rates are measurements of this
host, toolchain and focused invocation, not estimates of CI's rate.

## Mechanism and source evidence

All source line references below refer to cce94b919 / 6245bbdc, not to the
unrelated checkout used to store this report.

- test/codegen/forward_adaptation.goose:32 returns E.B { s: 3 };
  line 35 returns E.A { n: 9 }. Lines 69–74 forward these through fixed.
  The golden file test/expected/forward_adaptation.out:4–5 is correct.
- src/runtime_inline.h:80–86 gives gs_i64 alignment 1 through an aligned(1)
  typedef. src/codegen_types.h:609–618 emits a one-byte enum tag followed
  by a union of variant payloads. Here E_g is nine bytes, alignment one.
- generated-excerpts.txt records generated C with original C line numbers:
  E_g at 1268–1274; fixed_g at 2856–2871 returns this enum by value;
  to_fixed_g at 2886–2910 assigns the full payload to gs_lret_5_0.
  The caller at 1888–1889 receives the struct into e_g.
- Local Clang 18.1.8 lowers this nine-byte aggregate return as a single
  i64. The ninth byte, which is the payload's most significant byte,
  is not carried by that return. A stale high byte explains why the small
  positive payloads retain their low bits while becoming large negatives.
  The full generated program's optimized IR loads/stores only eight bytes
  from gs_lret_5_0 into e_g and marks the remaining byte undef.
- aggregate-return.c isolates the same C type and return pattern without
  Goose or reassociation. aggregate-return-O0.ll:31–36 copies nine bytes
  into a return temporary but returns only an i64. Its caller at lines
  20–22 receives only eight bytes before copying nine. This is visible
  even in frontend IR at native -O0, before optimization.
- With a 0x98 seed in byte eight, the C reproducer compiled by local
  Clang 18 at -O1 with the same sanitizer flags prints
  -7493989779944505341, exactly the CI's corrupted value for 3. GCC 14.2.0
  compiling the same source at -O1 prints 3. This local reduction identifies
  a Clang aggregate-return lowering problem for this alignment/type shape;
  CI's differing patch release was not independently installed/tested.
- src/optimize_reassoc.h:117 is F1's added Return guard. This fixture reports
  zero reassociations with and without it, and generated C is identical.
  The guard cannot explain this output difference.

To rerun the standalone C reduction:

```sh
clang-18 -O1 -g -fsanitize=address,undefined -fno-sanitize=alignment \
  -fno-sanitize-recover=all -fno-omit-frame-pointer \
  rebase-notes/pr131-forward-adaptation/aggregate-return.c -o /tmp/aggregate-return
/tmp/aggregate-return
clang-18 -O0 -S -emit-llvm \
  rebase-notes/pr131-forward-adaptation/aggregate-return.c -o /tmp/aggregate-return.ll
gcc -O1 rebase-notes/pr131-forward-adaptation/aggregate-return.c -o /tmp/aggregate-return-gcc
/tmp/aggregate-return-gcc
```

No compiler fix, golden change, PR edit, push, PR creation, or PR comment
was made. The full sanitizer suite was not rerun; the four known unrelated
failures were outside this focused investigation.

## Complete expected and actual text

### Expected

```text
-5 -6 1099511627776.0 -7.0
200 -300 1.5 2.25
P { 1, 2 } 5 abcd 6
B { 3 } 4 B { 3 } 4
A { 9 } 10 B { 7 } 8
5 A { 6 } Text { "hey" } 11
V { [1, 2, 3] } 3
W { 12 } 13
X { "xs" } 14
1 abc 3
hij 2
defg 3
ij 4
lm 5
hij! 2 [7, 8, 9, 0] 6
ij! 4 [4, 5, 0] 7
[1, 2, 3] xyz
30 -1.0 -2 40.0
Text { "hey" } 21 V { [1, 2, 4] } 4
Text { "hey" } 3 V { [1, 2, 3] } 3 Text { "hey" } 3
Text { "early" } 1 V { [9, 9] } 1 Text { "far" } 2
```

### CI actual

```text
-5 -6 1099511627776.0 -7.0
200 -300 1.5 2.25
P { 1, 2 } 5 abcd 6
B { -7493989779944505341 } 4 B { 3 } 4
A { -7493989779944505335 } 10 B { 7 } 8
5 A { 6 } Text { "hey" } 11
V { [1, 2, 3] } 3
W { 12 } 13
X { "xs" } 14
1 abc 3
hij 2
defg 3
ij 4
lm 5
hij! 2 [7, 8, 9, 0] 6
ij! 4 [4, 5, 0] 7
[1, 2, 3] xyz
30 -1.0 -2 40.0
Text { "hey" } 21 V { [1, 2, 4] } 4
Text { "hey" } 3 V { [1, 2, 3] } 3 Text { "hey" } 3
Text { "early" } 1 V { [9, 9] } 1 Text { "far" } 2
```

### Local actual (one failing PR-head run)

```text
-5 -6 1099511627776.0 -7.0
200 -300 1.5 2.25
P { 1, 2 } 5 abcd 6
B { -2882303761517117437 } 4 B { 3 } 4
A { -2882303761517117431 } 10 B { 7 } 8
5 A { 6 } Text { "hey" } 11
V { [1, 2, 3] } 3
W { 12 } 13
X { "xs" } 14
1 abc 3
hij 2
defg 3
ij 4
lm 5
hij! 2 [7, 8, 9, 0] 6
ij! 4 [4, 5, 0] 7
[1, 2, 3] xyz
30 -1.0 -2 40.0
Text { "hey" } 21 V { [1, 2, 4] } 4
Text { "hey" } 3 V { [1, 2, 3] } 3 Text { "hey" } 3
Text { "early" } 1 V { [9, 9] } 1 Text { "far" } 2
```

### Complete CI diff

```text
--- test/expected/forward_adaptation.out
+++ CI actual
@@ -1,8 +1,8 @@
 -5 -6 1099511627776.0 -7.0
 200 -300 1.5 2.25
 P { 1, 2 } 5 abcd 6
-B { 3 } 4 B { 3 } 4
-A { 9 } 10 B { 7 } 8
+B { -7493989779944505341 } 4 B { 3 } 4
+A { -7493989779944505335 } 10 B { 7 } 8
 5 A { 6 } Text { "hey" } 11
 V { [1, 2, 3] } 3
 W { 12 } 13
```

### Complete local diff

```text
--- test/expected/forward_adaptation.out
+++ local actual
@@ -1,8 +1,8 @@
 -5 -6 1099511627776.0 -7.0
 200 -300 1.5 2.25
 P { 1, 2 } 5 abcd 6
-B { 3 } 4 B { 3 } 4
-A { 9 } 10 B { 7 } 8
+B { -2882303761517117437 } 4 B { 3 } 4
+A { -2882303761517117431 } 10 B { 7 } 8
 5 A { 6 } Text { "hey" } 11
 V { [1, 2, 3] } 3
 W { 12 } 13
```
