// error: argument 1: cannot pass u64 as u8
fn accept(n: u8) { print(n); }
fn main() {
    var c = true;
    var shift = 1;
    accept((if c { 18446744073709551615 } else { 1 }) << shift);
}
