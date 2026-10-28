// error: the branches' constants 0 to 9223372036854775808 do not all fit u32
fn accept(n: u32) { print(n); }
fn main() {
    var c = true;
    accept(if c { 0 } else { 9223372036854775808 });
}
