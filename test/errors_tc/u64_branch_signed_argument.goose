// error: the branches' constants 1 to 18446744073709551615 do not all fit i64
fn accept(n: i64) { print(n); }
fn main() {
    var c = true;
    accept(if c { 18446744073709551615 } else { 1 });
}
