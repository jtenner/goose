# Finding 5 verification

The focused check confirms the suspected defect on current local master,
`ad75c5af7afdd589a9ba215e9e04ac9b01f24505`. This is also the hunt report's baseline.
The freshly fetched `origin/master` is `4d64db59728578ef6c58f85aa40f1b4d7bcc88e6`;
local master was tested without changing either branch.

No covering unmerged fix was found. Both remotes were fetched before the branch scan.
No unmerged commit changes `src/optimize_tre.h`. Unmerged changes to `src/optimize.h`
add benchmark roots and remap root components in the inliner. Related typecheck and
code-generation changes concern root components. They do not change this integer
accumulator case. Raw refs and patches are in `evidence/branch_scan.txt` and
`evidence/related_unmerged_changes.txt`.

The fixture copies only `leave_arg` from the hunt fixture and calls it with 0, 1, 2,
and 3. Expected results are 0, 100, 110, and 120. Its `return 100` exits the current
frame during argument evaluation. It abandons that frame's pending addition.
Each outer frame adds 10.

The source trace at master is as follows:

1. `docs/goose_spec.md:198` requires left-to-right evaluation.
   `src/codegen_nodes.h:1239` sends a return targeting the current function to
   `GenNormalReturn`; the argument block does not start a new function frame.
2. `src/optimize_tre.h:214` accepts `10 + self(argument)` as an accumulator candidate.
   `Applicable` at line 389 does not reject a local return in the argument.
3. `Step` at lines 285-289 inserts `acc += 10` before the argument's evaluation.
   The single argument is evaluated by the parameter assignment at lines 313-319.
4. `RwWalk` walks through argument expressions. `FoldReturns` at lines 363-373
   changes the nested `return 100` into `return acc + 100`.
5. `Run` at lines 492-493 rewrites the body before it folds returns. Thus for input 2,
   two loop steps add 10 before the early return uses accumulator 20. The result is
   120. In the source, only the outer frame adds 10 to 100, so the result must be 110.
6. `src/optimize_tre.h:532` disables this rewrite at `-O0`.

Line-numbered source excerpts are in `evidence/source_trace.txt`.

A fresh separate compiler build used the unchanged master product source.
It used CMake/Ninja, no optional builtin packages, one build job, and CPU priority
15. The host C/C++ compiler used `-O0 -DNDEBUG` to limit build work. This is separate
from the Goose optimization levels under test. The build passed. Build commands,
logs, source identity, tool versions, and the executable SHA-256 are saved under
`evidence/build.log` and `evidence/build_identity.txt`. The old prebuilt binary of
unknown build commit was not used.

The focused checker ran exactly two compiler invocations:

```sh
python3 test/verify_goose_f5/check_abandoned_accumulator.py --goose /tmp/goose-f5-build-alaxuhp8/goose --evidence-dir test/verify_goose_f5/evidence
```

Observed results:

```text
-O0 leave_arg(0): expected 0; actual 0; PASS
-O0 leave_arg(1): expected 100; actual 100; PASS
-O0 leave_arg(2): expected 110; actual 110; PASS
-O0 leave_arg(3): expected 120; actual 120; PASS
-O2 leave_arg(0): expected 0; actual 0; PASS
-O2 leave_arg(1): expected 100; actual 110; FAIL
-O2 leave_arg(2): expected 110; actual 120; FAIL
-O2 leave_arg(3): expected 120; actual 130; FAIL
```

The checker exits 1 because of these wrong results. Both compiler invocations exit
0. Diagnostics show no inlining or base-case folding. `-O0` has zero tail loops;
`-O2` has one tail loop. Raw streams and process results are in `evidence/`.

The independent read-only Claude source review is pending. Its result will be added
at the final checkpoint. No product source was changed. No full test suite,
benchmarks, timing tests, or performance measurements were run.

Verdict: CONFIRMED.
Branch: `verify/goose-f5-tre-accum`.
