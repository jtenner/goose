fn accept(n: u64) { print(n); }
fn main() {
    var c = true;
    accept(if c { 18446744073709551614 } else { 18446744073709551615 });
}
