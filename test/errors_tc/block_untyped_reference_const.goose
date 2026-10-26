// error: cannot assign through this path
// Inferred references keep the argument's const protection.
fn invoke<F>() {
    let xs: const i64[>..] = [1, 2];
    F(xs);
}
fn main() { invoke() { x => x[0] = 3; }; }
