// High unsigned branch constants keep their full range at each join.
fn accept(n: u64) { print(n); }
fn floating(n: f64) { print(n > 0.0); }
fn original(c: bool) {
    accept(if c { 18446744073709551615 } else { 1 });
}
fn reversed(c: bool) {
    accept(if c { 1 } else { 18446744073709551615 });
}
fn nested(c: bool, d: bool) {
    accept(if c { if d { 18446744073709551615 } else { 0 } } else { 2 });
}
fn main() {
    original(true); original(false); reversed(true); reversed(false);
    nested(true, true); nested(true, false); nested(false, true);
    // Retained controls: a typed binding and two high unsigned branches.
    var c = true;
    let n: u64 = if c { 18446744073709551615 } else { 1 };
    accept(n);
    accept(if c { 18446744073709551614 } else { 18446744073709551615 });
    // The signed boundary remains an ordinary adaptable signed range.
    print((if c { 9223372036854775807 } else { -1 }));
}
