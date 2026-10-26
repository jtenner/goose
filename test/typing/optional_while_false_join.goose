// Narrow after the loop settles, including rebinds and continue back edges.
fn rebound() -> i64 {
    var x = 7;
    var n: i64? = null;
    while !n {
        n .= x;
        continue;
    }
    return n;
}

// A break preserves narrowing only when its own state proves non-null.
fn joined(c: bool) -> i64 {
    var x = 9;
    var n: i64? = null;
    while n == null {
        n .= x;
        if c { break; }
    }
    return n;
}

// A false disjunction proves that both optional values are non-null.
fn pair(a: i64?, b: i64?) -> i64 {
    while !a || b == null { return 1; }
    return a + b;
}
fn main() {
    var x = 3;
    var y = 4;
    print(rebound());
    print(joined(false));
    print(joined(true));
    print(pair(null, y));
    print(pair(x, null));
    print(pair(x, y));
}
