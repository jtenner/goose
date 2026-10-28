// error: branches have mismatched types: i64 vs u64
fn accept(n: u64) { print(n); }
fn main() {
    var c = true;
    accept(if c { -1 } else { 18446744073709551615 });
}
