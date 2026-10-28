// error: constant operands have no common type (one is above i64.max, the other negative)
fn main() {
    var c = true;
    print((if c { 18446744073709551615 } else { 1 }) + -1);
}
