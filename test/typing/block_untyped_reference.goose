// An untyped block parameter binds a non-fixed lvalue by reference (§4.1).
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    F(xs);
    print(xs.len);
}
fn grow(xs) { xs.push(3); }
fn main() {
    invoke() { x => x.push(3) };
    invoke() { x: i64[>..]& => x.push(3) };
    invoke(grow);
}
