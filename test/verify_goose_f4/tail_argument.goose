recursive fn keep_first(var x: i64, n: i64) -> i64 {
    let before_basecase = 0;
    if n == 0 { return x; }
    return keep_first(x, { x += 1; n - 1 });
}
fn main() {
    print(keep_first(7, 0));
    print(keep_first(7, 3));
}
