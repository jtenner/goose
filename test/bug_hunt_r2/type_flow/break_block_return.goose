fn get() -> i64 {
    block { break { return 7; 3 }; };
}
fn main() { print(get()); }
