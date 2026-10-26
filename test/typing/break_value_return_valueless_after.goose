// A break value that returns does not mix a valued exit with a bare exit.
fn after(c: bool) -> i64 {
    block {
        if c { break; }
        break { return 7; 3 };
    };
    return 9;
}
fn main() { print(after(true)); print(after(false)); }
