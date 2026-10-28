// error: argument 1: cannot pass u64 as i64
fn accept(n: i64) { print(n); }
fn main() {
    var c = true;
    accept(block { if c { break 18446744073709551615; } 1 });
}
