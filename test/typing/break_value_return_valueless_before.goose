// A break value that returns does not mix a valued exit with a bare exit.
fn before(c: bool) -> i64 {
    block {
        if c { break { return 7; 3 }; }
        break;
    };
    return 9;
}
fn main() { print(before(true)); print(before(false)); }
