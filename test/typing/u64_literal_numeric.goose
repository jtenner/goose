// High unsigned branch constants keep their full range at each join.
fn accept(n: u64) { print(n); }
fn floating(n: f64) { print(n > 0.0); }
fn shared(c: bool) {
    var typed: u64 = 7;
    // A literal construct also meets a typed branch or numeric operand.
    accept(if c { if c { 18446744073709551615 } else { 1 } } else { typed });
    print((if c { 18446744073709551615 } else { 1 }) == 18446744073709551615);
    print((if c { 18446744073709551615 } else { 1 }) + typed);
    print((if c { 18446744073709551615 } else { 9223372036854775808 }) + 1);
    floating(if c { 18446744073709551615 } else { 1 });
    // Signed shift inference must not read the unsigned range as negative.
    print((if c { 18446744073709551615 } else { 1 }) << 1);
}
fn main() {
    shared(true); shared(false);
}
