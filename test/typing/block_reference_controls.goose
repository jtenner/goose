// Typed references and named untyped functions retain their behavior.
// Untyped scalar and fixed-array parameters receive independent copies.
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    F(xs);
    print(xs.len);
}
fn grow(xs) { xs.push(3); }
fn fixed<F>() {
    var n = 4;
    var a: i64[2] = [5, 6];
    F(n, a);
    print(n, " ", a);
}
fn main() {
    invoke() { x: i64[>..]& => x.push(3) };
    invoke(grow);
    fixed() { var n, var a => n = 40; a[0] = 50; print(n, " ", a); };
}
