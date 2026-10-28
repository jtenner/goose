// error: the branches' constants 1 to 18446744073709551615 do not all fit i64
fn main() {
    var c = true;
    var n: i64 = 7;
    print((if c { 18446744073709551615 } else { 1 }) + n);
}
