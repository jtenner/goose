// error: branches have mismatched types: i64[2] vs i64[3]
// A resolved generic fixed-array parameter is not a slice destination.
fn invoke<T, F>(sample: T) {
    var a = [1, 2];
    var b = [3, 4, 5];
    F(if a[0] == 1 { a } else { b });
}
fn run<T>(sample: T) {
    invoke(sample) { x: T => print(x.len); };
}
fn main() { run([7, 8]); }
