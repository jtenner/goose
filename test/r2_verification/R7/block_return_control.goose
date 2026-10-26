fn get() -> i64 {
    block { return 7; };
}
fn main() { print(get()); }
