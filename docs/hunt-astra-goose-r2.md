# Goose correctness hunt, round 2

Status: in progress. A finding is counted only after a focused reproduction confirms it.

Source baseline: `d4dd45a53c4311b97c3a5d55af60ff73ad98fedf` on `hunt/astra-goose-r2`.

## Scope and rules

The round 1 report was read from `hunt/astra-goose-r1:BUG_HUNT_REPORT.md` before review. All eleven findings and their fix areas are excluded: min/max reassociation, tail recursion rewriting, f32 constant cast rounding, LSP completion and call hierarchy, UTF-8 iteration, line input, fixed decimal formatting, and process wrappers. All benchmark tooling and native benchmark code are excluded.

This round checks ordinary compiler semantics in type checking, C generation, and the bundled TinyCC backend. Only small functional tests are allowed. No benchmarks, timing, measurement leases, or full test suites. No product code changes.

No project `AGENTS.md` exists in this worktree, its parent directories, or the main checkout. The rules supplied in the conversation apply. No Claude review is used. The T3 Codex provider probe failed with exit code 1; six native GPT-6.1-Sol workers with high reasoning cover separate areas.

## Review assignments

- Calls and types: overloads, generics, return types.
- Expressions and builtins: operators, coercion, type inference.
- Aggregate C generation: construction, enums, optional values.
- Control-flow C generation: statements, calls, evaluation order.
- TinyCC: generated C, numeric and ABI behavior.
- Type-checking flow: return types, match, loops, expansion.
- Parent: build provenance, independent reproduction, report checkpoints.

## Validation

The local compiler was built from the source baseline with GCC 14.2.0 and CMake/Ninja, Debug configuration with `-O0 -g0`, and no external bundled packages. Build exit: 0. Executable: `build-hunt-r2/goose`. SHA-256: `89782b6b17b5e8229b6daf2211ad7a6d9365541a3a3ed3bc22a84a289eca07cc`. All findings below were reproduced with this executable. Product source is unchanged.

```sh
cmake -S . -B build-hunt-r2 -G Ninja -DCMAKE_BUILD_TYPE=Debug -DGOOSE_BUILTIN_LIBS= -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_C_FLAGS_DEBUG='-O0 -g0'
cmake --build build-hunt-r2 -j 3
```

The standalone checks exit 1 while the documented defects remain. Successful controls must return the stated output. No runtime performance claim is made.

## Verified findings

### R1: Array equality checks a single assignment twice

Severity: medium. Source: `src/typecheck_exprs.h:1876–1888`, especially `Operand` at lines 1880 and 1887. Initial operand checks: `src/typecheck_nodes.h:438–439`.

```goose
fn main() {
    let x: i64;
    print([1] == (block { x = 2; [1, 2] }));
    print(x);
}
```

Expected: `false`, then `2`. Actual: exit 1 with `cannot assign to let x`. Different array kinds may compare as slices (§4.5), and an uninitialized `let` may be assigned once (§4.4). The checker first checks the operands, wraps them in whole-array slices, then checks them again without restoring flow state. The second check sees the first check's assignment.

Reproduce: `python3 test/bug_hunt_r2/types_exprs/check_rechecks.py --goose build-hunt-r2/goose`. `equality_recheck.goose` fails with that diagnostic. The same-size comparison and the comparison with the right operand first stored in a local both pass.

Fix brief: apply operand flow effects only once during array equality adaptation. Rechecking must start from the correct incoming flow state while retaining the required slice-view checks and left-to-right order. Keep both controls.

### R2: Inferred generic struct construction checks a field assignment twice

Severity: medium. Source: `src/typecheck_nodes.h:369` and `:395`.

```goose
struct Box<T> { value: T }
fn main() {
    let x: i64;
    let b = Box { value: (block { x = 2; 1 }) };
    print(b.value, x);
}
```

Expected: infer the field type and print `12`. Actual: exit 1 with `cannot assign to let x`. The inference pass calls `CheckV` on the field, then `CheckInits` checks it again with the first pass's assignment state still active. Explicit `Box<i64>` bypasses inference and prints `12`.

Reproduce with the R1 command. `struct_infer_recheck.goose` fails with the exact diagnostic; `struct_explicit_type.goose` passes.

Fix brief: preserve flow state across the inference pass, or safely reuse checked fields. Preserve source order and apply each field's effects once. This is a separate entry point from R1 and needs its own regression test.

### R3: An untyped block parameter does not bind a non-fixed lvalue by reference

Severity: medium. Source: `src/typecheck_calls.h:3815–3818` and `:3831`. Named calls use `RefArg` at lines 354–370.

```goose
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    F(xs);
    print(xs.len);
}
fn main() { invoke() { x => x.push(3) }; }
```

Expected: `3`. Untyped parameters receive non-fixed lvalues by reference (§3.8, §4.1, §7.1). Actual: exit 1 with `xs is not fixed-size and is not copied implicitly`. `CheckFunValCall` infers the natural value type without normal reference adaptation, then `CheckArg` requests a copy.

Reproduce: `python3 test/bug_hunt_r2/types_calls/check.py --goose build-hunt-r2/goose`. `block_untyped.goose` fails. An explicit block parameter `x: i64[>..]&` and a named function with an untyped parameter both print `3`.

Fix brief: use the normal untyped-parameter reference inference for block calls before argument validation. Preserve fixed-value copying and explicit reference semantics. Keep the passing controls.

### R4: A generic block parameter resolved to a slice still rejects joined arrays

Severity: medium. Source: `src/typecheck_calls.h:3820`; the resolved type is already available at lines 3811–3813.

`block_generic_slice.goose` binds outer `T` to `i64[:]` and declares the block parameter `x: T`. The argument selects between arrays of length 2 and 3. Expected: compile and print `2`. Actual: exit 1 with `branches have mismatched types: i64[2] vs i64[3]`. Sections 3.10 and 6.4 permit these arrays to join at a slice destination.

Line 3820 tests the original annotation node (`T`) instead of the resolved parameter type (`i64[:]`). It incorrectly calls `NoArrayJoin`. The control changes only the block annotation to the concrete slice type and prints `2`.

Reproduce with the R3 command. Complete fixture and fix evidence: `test/bug_hunt_r2/types_calls/README.md`.

Fix brief: decide whether an array join is allowed from the resolved parameter type. Retain both generic and concrete annotation tests.

### R5: TinyCC uses the wrong SysV ABI for mixed integer/float structs

Severity: high. Source: `third_party/tinycc/x86_64-gen.c:1101`, `:1129–1134`, and return classification at `:1197`.

The x86-64 classifier merges every field's register class into one class for the whole struct. For `struct Mixed { x: i64, y: f64 }`, this selects two integer registers. Native x86-64 SysV code requires one integer register and one floating-point register. Returns use the same faulty classification.

Reproduce on Linux x86-64: `python3 test/bug_hunt_r2/tinycc/check_mixed_abi.py --goose build-hunt-r2/goose`. The script builds a small C shared library, calls it from Goose, then compiles the same generated C with GCC. The argument test includes scalar integer/float controls and a distinct trailing float argument. The return test checks each returned field. All inputs are ordinary numeric values.

At both Goose `-O0` and `-O2`, argument output is `1, 1, 0` instead of `1, 1, 1`; return output is `true, false` instead of `true, true`. The host-compiled generated C gives the expected results. The initial combined test and the later separate argument/return tests confirm the same defect. Processes finish normally; checker exit 1 means wrong output.

Fix brief: classify each SysV eightbyte separately and use those classes for argument placement and returns. Retain scalar controls and distinct argument/return tests. Check register exhaustion in the fix. No result is claimed for other operating systems or architectures.

### R6: A false while condition does not narrow the exit state

Severity: medium. Source: `src/typecheck_flow.h:1848`.

`fn get(n: i64?) -> i64 { while !n { return 1; } return n; }` is rejected with `expected a value of type i64, got i64?`. It must be accepted: the condition is false at the only loop exit, so `n` is non-null. The same failure occurs with `while n == null`. The specification at `docs/goose_spec.md:2010` requires the facts that hold at every exit, including the false condition.

`CheckWhile` saves state after checking the condition, narrows for the true body, then restores the saved state without false-condition narrowing. Fix brief: apply false-condition narrowing before joining break exit states. Keep the negative break control, since a break need not establish the same facts.

Reproduce: `python3 test/bug_hunt_r2/type_flow/check.py --goose build-hunt-r2/goose`. Both while fixtures fail. The equivalent if passes and prints `1`; a break while `n` can still be null is correctly rejected. Full fixtures and source trace: `test/bug_hunt_r2/type_flow/README.md`.

### R7: A break whose value already returned creates a false exit

Severity: medium. Source: `src/typecheck_flow.h:2152`; consumers at lines 1744 and 1829.

`fn get() -> i64 { loop { break { return 7; 3 }; }; }` must return `7`. Actual: rejection with `function get can fall off the end without returning value(s)`. A block instead of the loop has the same error. Placing `unknown()` after that loop reports an unknown function, although section 7.3 says unreachable suffixes are not checked.

Checking the break value makes control unreachable. `NoteBreak` still sets `hasbreak` before its reachability check. The enclosing construct then restores reachability from that flag. The unreachable break value also enters type joins. Fix brief: record neither an exit nor a joined break value when value evaluation has already left control flow. Cover both loop and block consumers and suffix pruning.

Reproduce with the R6 command. Loop, block, and unreachable-suffix fixtures fail for the stated reasons. The direct `loop { return 7; };` control passes and prints `7`.

### R8: A large unsigned literal prevents a valid argument branch join

Severity: medium. Source: `src/typecheck_flow.h:1016`, with `IntConsts` at `src/typecheck.h:2020`.

`fn accept(n: u64) { print(n); }` called with `accept(if c { 18446744073709551615 } else { 1 })` must accept both fitting branches. Actual: `branches have mismatched types: u64 vs i64`. The all-literal branch rule at `docs/goose_spec.md:2028` permits destination adaptation when every value fits.

`IntConsts` excludes unsigned values above `i64.max`. The combined literal branch path is skipped, and later adaptation refuses to adapt one literal to another. The unconstrained argument check fails before its destination can guide it. Fix brief: preserve the full unsigned range in branch metadata, or defer the join until the destination is known. Do not reinterpret a high unsigned value as a negative signed value.

Reproduce with the R6 command. With `c = true`, expected output is `18446744073709551615`; actual is the stated compile error. Explicitly binding the same branches to `u64` passes. Two large unsigned argument branches also pass. Full sources and outputs are in the type-flow README.

### R9: Composite equality compares relative offsets instead of target identity

Severity: medium. Source: `src/codegen_types.h:1262`, `:1273`, and `:1307`.

Reference members of a composite compare by target identity (`docs/goose_spec.md:1307`). A self-relative reference's stored offset depends on the field address. `BitwiseEq` treats such a reference as bytewise-comparable; `EqScalars` forces the containing struct onto the `memcmp` path. The target addresses are never decoded.

Reproduce: `python3 test/bug_hunt_r2/codegen_values/check_relative_equality.py --goose build-hunt-r2/goose`. The fixture creates valid nodes in a grow-only array. At both `-O0` and `-O2`, equal records pointing to the same target compare false, and otherwise equal records pointing to different targets compare true. Both programs exit 0; the checker exits 1. Direct reference identity, null, and self-comparison controls pass. Full source and evidence: `test/bug_hunt_r2/codegen_values/FINDINGS.md`.

Fix brief: compare decoded target addresses, including null handling, and exclude these fields from bytewise equality. Preserve each field's original address through nested layouts; a copied comparison temporary is the wrong origin. Disabling `memcmp` alone is insufficient. Shared callers include structs, variants, arrays, and variable-layout comparisons.

### R10: Pending-array inference checks push and append arguments twice

Severity: medium. Source: `src/typecheck_builtins.h:516` and `:521`, followed by normal argument checks at `:687` and `:703`.

`var out = []; let x: i64; out.push((block { x = 2; 1 }));` must infer the element type and accept the sole assignment. Actual: exit 1 with `cannot assign to let x`. Pending-array inference checks the argument to discover its type, then ordinary builtin checking checks it again with the changed assignment state. `append((block { x = 2; [1] }))` fails for the same reason.

Reproduce: `python3 test/bug_hunt_r2/types_exprs/check_rechecks.py --goose build-hunt-r2/goose`. Both pending-array fixtures fail with the specific diagnostic. Both explicitly typed `i64[>..]` controls pass and print `[1]2`, the expected output for the failing cases too.

Fix brief: retain inferred element metadata without committing argument effects before the final argument check. Preserve receiver growth and argument order. This is a third entry point in the repeated-check family, separate from R1 and R2.

### R11: Switching a const enum to variable mode removes const

Severity: medium. Source: `src/resolve.h:208–214` and `src/typecheck.h:1050`.

With `type Frozen = const E`, a variable declared `Frozen..` accepts a write to its integer payload. The same write through `const E..` is rejected. A generic `T..` with `T = const E` has the same failure; writing `const T..` restores rejection. Type aliases and generic substitution must preserve the const qualifier.

The resolver's variable-mode branch copies enum details but not the target's `cq` flag. Generic substitution creates a fresh variable-mode enum through `EnumOf`, also without carrying the bound type's qualifier. Both turn read-only payloads writable.

Reproduce: `python3 test/bug_hunt_r2/types_calls/check_alias_const.py --goose build-hunt-r2/goose`. `alias_const_enum` and `generic_const_enum` are wrongly accepted (exit 0). The written-const and already-variable-mode alias controls reject the write with `cannot assign through this path (const, or a read-only instantiation...)`. The accepted programs also run and print `2` at `-O0`.

Fix brief: preserve both use-site and resolved type qualifiers when changing enum mode in resolution and substitution. Keep alias and generic cases plus explicit const controls. The fixtures change only integer payloads; no memory-safety claim is made.

### R12: Forward alias-chain resolution drops an intermediate const qualifier

Severity: medium. Source: `src/resolve.h:192–195` and `:216–220`.

```goose
type A = B;
type B = const C;
type C = Item;
struct Item { x: i64 }
fn main() {
    var item: A = Item { x: 1 };
    item.x = 2;
    print(item.x);
}
```

Expected: reject the write through `A`, which aliases a const type. Actual: accepted and prints `2`. Reversing alias declarations, or using `B` directly in the forward version, restores the const-write diagnostic. Alias meaning must not depend on declaration order.

The resolver walks unresolved alias targets without collecting intermediate qualifiers. Its final copy preserves only the use-site and last target flags. An intermediate `const` is lost when the chain is still unresolved.

Reproduce with the R11 command. `alias_const_chain_forward` is wrongly accepted; reverse-order and direct-use controls are rejected for the expected reason. Full fixtures, rules, and source traces for R11/R12: `test/bug_hunt_r2/types_calls/README.md`.

Fix brief: accumulate qualifiers across the entire alias chain, or resolve each alias target before substitution. Keep declaration-order and direct-use controls. This is separate from R11: no enum or mode conversion is involved.

## Coverage and limits

Review is in progress. A checked path is not a claim that its whole subsystem is free of bugs.
