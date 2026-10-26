# Type and call review

Reviewed source: `47d155734b750965448ed61ad0e347e0b963324e`.
Compiler: `build-hunt-r2/goose`, built by the parent reviewer from this source.
Compiler SHA-256: `89782b6b17b5e8229b6daf2211ad7a6d9365541a3a3ed3bc22a84a289eca07cc`.
No product files were changed. No benchmarks or full test suites ran.

Run the focused checks:

```sh
python3 test/bug_hunt_r2/types_calls/check.py --goose "$PWD/build-hunt-r2/goose"
```

The checker exits 1 while the two bugs are present. Each failed case checks valid source that must compile and print the stated value. The current failures also show the specific diagnostic. Both failures were seen with the source-built compiler. All three controls passed with that compiler.

## 1. An untyped block parameter rejects a non-fixed local argument

Severity: medium. Location: `src/typecheck_calls.h:3815` (argument discovery at 3788–3792; ordinary call handling at 354–370).

`block_untyped.goose` calls a static block with a local resizable array. The block has an untyped parameter and pushes one element. Expected: compile and print `3`. Actual: exit 1 with `xs is not fixed-size and is not copied implicitly` at `F(xs)`.

Section 4.1 of `docs/goose_spec.md` says a non-fixed lvalue binds by reference at an untyped parameter. The named-call path applies `RefArg` before it infers parameter types. The block-call path does not. `NaturalType` at line 3815 thus gives the block parameter the array's value type. `CheckArg` at line 3831 then rejects the lvalue as an implicit copy.

Controls: `block_typed.goose` uses an explicit reference parameter; `named_untyped.goose` passes a named function with an untyped parameter. Both use the same local array and print `3`. Thus the failing case is not a prohibited copy or a missing writable reference.

Fix direction: give untyped block parameters the same non-fixed lvalue reference inference as named function parameters, while retaining the existing explicit parameter checks.

## 2. A generic block parameter bound to a slice rejects joined array branches

Severity: medium. Location: `src/typecheck_calls.h:3820`.

`block_generic_slice.goose` binds outer `T` to `i64[:]`, then declares the block parameter `x: T`. Its argument selects between `i64[2]` and `i64[3]` arrays. Expected: compile and print `2`. Actual: exit 1 with `branches have mismatched types: i64[2] vs i64[3]`.

The annotation is resolved through the defining environment at lines 3811–3813, producing the correct slice parameter type. Line 3820 then checks `params[i].type->kind`, the original `T` node, instead of that resolved parameter type. It therefore calls `NoArrayJoin` before the argument is checked as a slice. Sections 3.10 and 6.4 allow whole-array slice conversion for a parameter and allow these array branches to join at a slice destination.

Control: `block_concrete_slice.goose` differs only in spelling the block annotation `i64[:]` instead of `T`; it prints `2`.

Fix direction: make the array-join decision from the resolved block parameter type.

## Coverage and limits

The review read `type_queries.h` in full. It read call resolution, generic inference and dispatch in `typecheck_calls.h:1–482, 568–1304`; function body and return checks in `2906–3060, 3170–3411, 3604–3734`; and static block calls in `3768–3928`. It also read type instantiation and selected type helpers in `typecheck_types.h:1–235, 305–529, 592–761`, plus the concrete type equality and selected branch-join helpers. These are inspected areas, not a claim that all their behavior is clear of defects. The remaining call, root, lifetime and type helper code was not fully audited.

Three other observations were not promoted: a multi-result tail call differs from explicit `return`; renaming a nested generic parameter can change shadowing; direct literal arguments to a block differ from a named untyped function. Their intended behavior needs further review. Case dispatch counting all applicable overloads agrees with the explicit rule in section 8.2 and was dropped.
