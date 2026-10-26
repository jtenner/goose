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

## Coverage and limits

Review is in progress. A checked path is not a claim that its whole subsystem is free of bugs.
