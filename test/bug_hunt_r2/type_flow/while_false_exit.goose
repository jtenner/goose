fn get(n: i64?) -> i64 {
    while !n { return 1; }
    return n;
}
fn main() { print(get(null)); }
