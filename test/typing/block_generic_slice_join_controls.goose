// Concrete slices, explicit slice branches, scalars, and fixed arrays keep
// their existing block parameter behavior.
fn arrays<F>(c: bool) {
    var a = [1, 2];
    var b = [3, 4, 5];
    F(if c { a } else { b });
}
fn slices<F>(c: bool) {
    var a = [1, 2];
    var b = [3, 4, 5];
    F(if c { a[..] } else { b[..] });
}
fn run<T>(sample: T, c: bool) {
    arrays(c) { x: i64[:] => print(x.len); };
    slices(c) { x: T => print(x.len); };
}
fn values<T, F>(a: T, b: T, c: bool) {
    F(if c { a } else { b });
}
fn scalar<T>(a: T, b: T, c: bool) {
    values(a, b, c) { x: T => print(x); };
}
fn fixed<T>(a: T, b: T, c: bool) {
    values(a, b, c) { x: T => print(x.len, " ", x[0]); };
}
fn main() {
    var data = [7];
    let sample: i64[:] = data;
    run(sample, true);
    run(sample, false);
    scalar(11, 22, true);
    scalar(11, 22, false);
    fixed([1, 2], [3, 4], true);
    fixed([1, 2], [3, 4], false);
}
