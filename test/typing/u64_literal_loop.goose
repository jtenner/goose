// High unsigned branch constants keep their full range at each join.
fn accept(n: u64) { print(n); }
fn floating(n: f64) { print(n > 0.0); }
fn looped(c: bool) {
    accept(loop { if c { break 18446744073709551615; } break 1; });
    accept(loop { if c { break 1; } break 18446744073709551615; });
}
fn main() {
    looped(true); looped(false);
}
