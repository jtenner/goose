// High unsigned branch constants keep their full range at each join.
fn accept(n: u64) { print(n); }
fn floating(n: f64) { print(n > 0.0); }
fn matched(n: i64) {
    accept(match n { 0 => 18446744073709551615, 1 => 9223372036854775808, _ => 1 });
}
fn main() {
    matched(0); matched(1); matched(2);
}
