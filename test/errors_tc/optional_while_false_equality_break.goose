// error: expected a value of type i64, got i64?
// A break can exit the null-equality loop with a null value.
fn get(n: i64?) -> i64 {
    while n == null { break; }
    return n;
}
fn main() { print(get(null)); }
