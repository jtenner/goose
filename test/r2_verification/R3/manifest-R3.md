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

