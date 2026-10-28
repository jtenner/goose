// warning: its constants 1 to 18446744073709551615 fit u64 here
fn show(c: bool) {
    let n = (if c { 18446744073709551615 } else { 1 }) as u64;
    print(n);
}
fn main() { show(true); show(false); }
