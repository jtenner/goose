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
