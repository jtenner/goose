# Focused coverage checks

These are exploratory checks, not part of the normal test suite. They found no additional defect. Run from the repository root with the source-built compiler at `build-hunt-r2/goose` and host `cc` installed:

```sh
mkdir -p /tmp/goose-r2-tinycc
python3 test/bug_hunt_r2/coverage/scalar_check.py
python3 test/bug_hunt_r2/coverage/float_condition_check.py
python3 test/bug_hunt_r2/coverage/float_cast_check.py
build-hunt-r2/goose test/bug_hunt_r2/coverage/control_smoke.goose -O0
build-hunt-r2/goose test/bug_hunt_r2/coverage/control_smoke.goose -O2
```

The three exploratory scripts print comparison results and save raw command results under `/tmp/goose-r2-tinycc`; their process exit alone is not an assertion of success. The recorded outputs were also compared against their reference files by the parent reviewer. Summary: `../coverage.json`.

The control-flow fixture must print `12`, `4 0`, `2`, and `1`, each on a separate line. It checks argument order, continue, break, and a break inside a match. It does not test the excluded tail-recursion transforms.

No benchmark or timing measurement is performed. The scripts use small fixed input sets, not fuzzing or the full project suite.
