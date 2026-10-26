fn invoke<T, F>(sample: T) {
    var a = [1, 2];
    var b = [3, 4, 5];
    let c = a[0] == 1;
    F(if c { a[..] } else { b[..] });
}
fn run<T>(sample: T) {
    invoke(sample) { x: T => print(x.len) };
}
fn main() {
    let data = [7];
    let sample: i64[:] = data;
    run(sample);
}
