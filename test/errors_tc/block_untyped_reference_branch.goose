// error: xs is not fixed-size and is not copied implicitly
// A control construct is a value, with no reference destination to bind to.
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    F(if xs.len > 1 { xs } else { xs });
}
fn main() { invoke() { x => print(x.len) }; }
