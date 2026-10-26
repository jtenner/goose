// Either order of null equality proves non-null at the false exit.
fn get(n: i64?) -> i64 {
    while n == null { return 1; }
    return n;
}
fn reversed(n: i64?) -> i64 {
    while null == n { return 2; }
    return n;
}
fn main() {
    var x = 7;
    print(get(null));
    print(get(x));
    print(reversed(null));
    print(reversed(x));
}
