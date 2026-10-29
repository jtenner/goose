# PR 131 forward_adaptation diagnosis

Diagnosis in progress. No changes to the PR branch and no publication.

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
