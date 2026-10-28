// warning: its constants 1 to 18446744073709551615 fit u64 here
fn accept(n: u64) { print(n); }
fn show(c: bool) {
    accept((if c { 18446744073709551615 } else { 1 }) as u64);
}
fn main() { show(true); show(false); }
