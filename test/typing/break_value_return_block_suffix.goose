// A return in a break value leaves no exit from this construct.
fn get() -> i64 {
    block { break { return 7; 3 }; };
    unknown();
}
fn main() { print(get()); }
