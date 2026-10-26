Source: 5739c77356f6cabba47bac3ded6086bf698494d1:docs/hunt-astra-goose-r2.md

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

