fn accept(n: u64) { print(n); }
fn main() {
    var c = true;
    let n: u64 = if c { 18446744073709551615 } else { 1 };
    accept(n);
}
