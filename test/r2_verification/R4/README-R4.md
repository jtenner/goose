## 2. A generic block parameter bound to a slice rejects joined array branches

Severity: medium. Location: `src/typecheck_calls.h:3820`.

`block_generic_slice.goose` binds outer `T` to `i64[:]`, then declares the block parameter `x: T`. Its argument selects between `i64[2]` and `i64[3]` arrays. Expected: compile and print `2`. Actual: exit 1 with `branches have mismatched types: i64[2] vs i64[3]`.

The annotation is resolved through the defining environment at lines 3811–3813, producing the correct slice parameter type. Line 3820 then checks `params[i].type->kind`, the original `T` node, instead of that resolved parameter type. It therefore calls `NoArrayJoin` before the argument is checked as a slice. Sections 3.10 and 6.4 allow whole-array slice conversion for a parameter and allow these array branches to join at a slice destination.

Control: `block_concrete_slice.goose` differs only in spelling the block annotation `i64[:]` instead of `T`; it prints `2`.

Fix direction: make the array-join decision from the resolved block parameter type.

