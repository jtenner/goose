fn grow(x) { x.push(3); }
fn invoke<F>() {
    var xs: i64[>..] = [1, 2];
    F(xs);
    print(xs.len);
}
fn main() { invoke(grow); }
