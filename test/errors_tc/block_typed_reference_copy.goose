// error: xs is not fixed-size and is not copied implicitly
// An explicit value annotation still requires an explicit copy.
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    F(xs);
}
fn main() { invoke() { x: i64[>..] => print(x.len) }; }
