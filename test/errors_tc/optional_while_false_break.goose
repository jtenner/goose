// error: expected a value of type i64, got i64?
// A break can exit while n is null. The false condition cannot narrow it.
fn get(n: i64?) -> i64 {
    while !n { break; }
    return n;
}
fn main() { print(get(null)); }
