### R6: A false while condition does not narrow the exit state

Severity: medium. Source: `src/typecheck_flow.h:1848`.

`fn get(n: i64?) -> i64 { while !n { return 1; } return n; }` is rejected with `expected a value of type i64, got i64?`. It must be accepted: the condition is false at the only loop exit, so `n` is non-null. The same failure occurs with `while n == null`. The specification at `docs/goose_spec.md:2010` requires the facts that hold at every exit, including the false condition.

`CheckWhile` saves state after checking the condition, narrows for the true body, then restores the saved state without false-condition narrowing. Fix brief: apply false-condition narrowing before joining break exit states. Keep the negative break control, since a break need not establish the same facts.

Reproduce: `python3 test/bug_hunt_r2/type_flow/check.py --goose build-hunt-r2/goose`. Both while fixtures fail. The equivalent if passes and prints `1`; a break while `n` can still be null is correctly rejected. Full fixtures and source trace: `test/bug_hunt_r2/type_flow/README.md`.

