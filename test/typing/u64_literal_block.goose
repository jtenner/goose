// High unsigned branch constants keep their full range at each join.
fn accept(n: u64) { print(n); }
fn floating(n: f64) { print(n > 0.0); }
fn blocked(c: bool) {
    accept(block { if c { break 18446744073709551615; } 1 });
    accept(block { if c { break 1; } 18446744073709551615 });
}
fn main() {
    blocked(true); blocked(false);
}
