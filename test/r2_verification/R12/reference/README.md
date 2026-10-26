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

The second pass resolved the multi-result tail observation as unsupported: section 7.1 gives all-result forwarding to explicit `return f()`, while an ordinary value use takes the first result. A body tail takes that ordinary value; a small inferred-tail control prints the first result. The source comment saying a tail is exactly like a return is broader than this documented rule, and was not used to report a bug.

Direct literals passed to an untyped block become typed values, while literal parameters forwarded into a block retain literal adaptation. The specification describes literal parameters inside named-function specializations and does not clearly require direct block literals to receive that treatment. The second pass confirmed the difference, but did not promote it as a defect. A renamed nested generic parameter can also change shadowing; that observation remains unverified. Case dispatch counting all applicable overloads agrees with the explicit rule in section 8.2 and was dropped.

The second pass also read `resolve.h:1–255`, `typecheck.h:1027–1145`, `typecheck_calls.h:254–331, 1379–1510`, and the relevant default-value helper and specification text. The empty-array default test was dropped because section 4.2 explicitly excludes types containing non-optional references without a declared default. A generic parameter-default array-join test was not counted as a new defect; it has the same declared-slice rule question as the recorded block case.


## 3. Adding enum variable mode drops a const qualifier

Severity: medium. Locations: `src/resolve.h:208–214` and `src/typecheck.h:1050`.

An alias `type Frozen = const E` must keep its qualifier when used as `Frozen..`. In `alias_const_enum.goose`, the declaration `var e: Frozen..` permits a write through a reference match binder into its integer payload and prints `2`. Expected: reject that write because `e` has const contents. The otherwise equal `written_const_enum.goose` declares `e: const E..` and receives the required `cannot assign through this path (const, or a read-only instantiation, §9.5)` diagnostic. `alias_const_enum_nomode.goose` puts `..` inside the const alias and also rejects the write.

At `resolve.h:208–214`, the alias use with `..` gets a new enum detail but never takes `target->cq`. The ordinary alias branch at line 220 combines target and use qualifiers. The variable-mode branch retains only the qualifier already on the use node.

The same loss occurs through a generic: `generic_const_enum.goose` calls `change<const E>()`, whose local is `e: T..`. It permits the write and prints `2`. `generic_written_const_enum.goose`, with `e: const T..`, rejects the same write. `SubstRaw` returns a fresh unqualified enum at `typecheck.h:1050`; the outer `Subst` restores only qualifiers written on `T..`, not the qualifier of the type bound to `T`.

Section 3.2 defines aliases as their target type. Section 9.5 says a const value's contents cannot be written and that adding const is implicit but dropping it is not. Adding variable mode changes the enum's representation, not its const qualification.

Fix direction: preserve both the use's qualifier and the resolved alias or generic target's qualifier when adding enum variable mode.

## 4. A forward alias chain loses an intermediate const qualifier

Severity: medium. Location: `src/resolve.h:192–195`.

`alias_const_chain_forward.goose` declares `A = B`, `B = const C`, `C = Item`, then `Item { x: i64 }`. A variable declared `A` accepts `item.x = 2` and the program prints `2`. Expected: reject the field write, because all these aliases name `const Item`.

`alias_const_chain_reverse.goose` reverses the type declarations but keeps the same alias graph and main body. It rejects the write with the const diagnostic. `alias_const_chain_direct.goose` keeps the forward declarations and changes only the variable annotation from `A` to `B`; it also rejects the write. Section 7.1 says top-level declarations are order-independent, and section 3.2 makes the aliases name the same type.

During the forward resolution of A's target, the loop at `resolve.h:192–195` follows B's still-unresolved `const C` node to C's target without retaining its qualifier. The later copy at lines 216–220 only combines the original use qualifier and the final target qualifier, so the intermediate const is lost. In reverse declaration order, B is already resolved and its qualifier reaches A.

Fix direction: retain qualifiers from all alias nodes followed by the resolution chain, or resolve each alias target fully before replacing its uses.

Run the new checks:

```sh
python3 test/bug_hunt_r2/types_calls/check_alias_const.py --goose "$PWD/build-hunt-r2/goose"
```

The checker exits 1 while the three affected forms are accepted. Five controls pass by rejecting the same write for the specific const reason. The three accepted forms were also run at `-O0` with the source-built compiler; each printed `2`. These tests use only ordinary integer payload or struct field writes. They do not access invalid storage.
