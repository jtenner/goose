### R4: A generic block parameter resolved to a slice still rejects joined arrays

Severity: medium. Source: `src/typecheck_calls.h:3820`; the resolved type is already available at lines 3811–3813.

`block_generic_slice.goose` binds outer `T` to `i64[:]` and declares the block parameter `x: T`. The argument selects between arrays of length 2 and 3. Expected: compile and print `2`. Actual: exit 1 with `branches have mismatched types: i64[2] vs i64[3]`. Sections 3.10 and 6.4 permit these arrays to join at a slice destination.

Line 3820 tests the original annotation node (`T`) instead of the resolved parameter type (`i64[:]`). It incorrectly calls `NoArrayJoin`. The control changes only the block annotation to the concrete slice type and prints `2`.

Reproduce with the R3 command. Complete fixture and fix evidence: `test/bug_hunt_r2/types_calls/README.md`.

Fix brief: decide whether an array join is allowed from the resolved parameter type. Retain both generic and concrete annotation tests.

