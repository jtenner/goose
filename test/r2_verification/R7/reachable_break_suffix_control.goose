fn get() -> i64 {
    loop { break 3; };
    unknown();
    return 7;
}
fn main() { print(get()); }
