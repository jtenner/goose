// A return in a break value leaves no exit from this construct.
fn get() -> i64 {
    loop { break { return 7; 3 }; };
    unknown();
}
fn main() { print(get()); }
