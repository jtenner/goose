// error: branches have mismatched types: u64 vs i64
fn accept(n: u64) { print(n); }
fn main() {
    var c = true;
    accept(if c { if c { 18446744073709551615 } else { 9223372036854775808 } } else { -1 });
}
