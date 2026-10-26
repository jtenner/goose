# Assigned manifest section

Source: `5739c77356f6cabba47bac3ded6086bf698494d1:docs/hunt-astra-goose-r2.md`.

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
