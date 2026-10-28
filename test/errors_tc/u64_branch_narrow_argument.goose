// error: argument 1: cannot pass u64 as u32
fn accept(n: u32) { print(n); }
fn main() {
    var c = true;
    accept(if c { 0 } else { 9223372036854775808 });
}
