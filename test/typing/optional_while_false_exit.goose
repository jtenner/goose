// The false condition is the only exit. It proves that n is non-null.
fn get(n: i64?) -> i64 {
    while !n { return 1; }
    return n;
}

// The equivalent if and a scalar loop keep their existing behavior.
fn if_get(n: i64?) -> i64 {
    if !n { return 1; }
    return n;
}
fn scalar(var n: i64) -> i64 {
    while n < 3 { n++; }
    return n;
}
fn main() {
    var x = 7;
    print(get(null));
    print(get(x));
    print(if_get(null));
    print(if_get(x));
    print(scalar(0));
    print(scalar(4));
}
