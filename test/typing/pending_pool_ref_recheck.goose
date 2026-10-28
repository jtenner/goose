// Returning a pool reference must retain the argument's single assignment.
fn main() {
    reusable var out = [];
    let x: i64;
    let r .= out.alloc_ref((block { x = 2; 1 }));
    print(out, " ", r + 0, " ", x);
}
