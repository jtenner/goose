# Source README, R3 section

## 1. An untyped block parameter rejects a non-fixed local argument

Severity: medium. Location: `src/typecheck_calls.h:3815` (argument discovery at 3788–3792; ordinary call handling at 354–370).

`block_untyped.goose` calls a static block with a local resizable array. The block has an untyped parameter and pushes one element. Expected: compile and print `3`. Actual: exit 1 with `xs is not fixed-size and is not copied implicitly` at `F(xs)`.

Section 4.1 of `docs/goose_spec.md` says a non-fixed lvalue binds by reference at an untyped parameter. The named-call path applies `RefArg` before it infers parameter types. The block-call path does not. `NaturalType` at line 3815 thus gives the block parameter the array's value type. `CheckArg` at line 3831 then rejects the lvalue as an implicit copy.

Controls: `block_typed.goose` uses an explicit reference parameter; `named_untyped.goose` passes a named function with an untyped parameter. Both use the same local array and print `3`. Thus the failing case is not a prohibited copy or a missing writable reference.

Fix direction: give untyped block parameters the same non-fixed lvalue reference inference as named function parameters, while retaining the existing explicit parameter checks.

