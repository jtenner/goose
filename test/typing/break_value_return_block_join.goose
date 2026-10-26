// A break value that returns contributes no type to later break joins.
fn get(c: bool) -> i64 {
    let value = block {
        if c { break { return 7; 3 }; }
        break 9;
    };
    return value;
}
fn main() { print(get(true)); print(get(false)); }
