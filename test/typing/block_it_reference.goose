// An implicit it parameter uses the same reference inference.
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    F(xs);
    print(xs.len);
}
fn main() { invoke() { it.push(3) }; }
