// A block's resolved generic slice parameter joins array branches (§6.4).
// Both branches must view their arrays rather than copy them.
fn invoke<T, F>(sample: T, c: bool) {
    var a = [1, 2];
    var b = [3, 4, 5];
    F(if c { a } else { b });
    print(a[0], " ", b[0]);
}
fn run<T>(sample: T, c: bool) {
    invoke(sample, c) { x: T =>
        print(x.len, " ", x[0]);
        x[0] += 10;
    };
}
fn main() {
    var data = [7];
    let sample: i64[:] = data;
    run(sample, true);
    run(sample, false);
}
