// Infer each parameter separately: non-fixed storage binds by reference;
// scalar and fixed-array lvalues are copied. An explicit & stays a reference.
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    var n = 4;
    var a: i64[2] = [5, 6];
    F(xs, n, a, &n);
    print(xs, " ", n, " ", a);
}
fn main() {
    invoke() { x, var n, var a, r =>
        x.push(n);
        n = 40;
        a[0] = 50;
        r += 1;
        print(n, " ", a);
    };
}
