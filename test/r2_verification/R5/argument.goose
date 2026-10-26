struct Mixed { x: i64, y: f64 }
extern "/home/dev/.t3/worktrees/goose/t3-ce497cf1/test/r2_verification/R5/libmixed.so" {
    fn scalar_i(x: i64) -> i32;
    fn scalar_f(x: f64) -> i32;
    fn mixed_in(m: Mixed, tail: f64) -> i32;
    fn mixed_out() -> Mixed;
}
fn main() {
    print(scalar_i(42));
    print(scalar_f(3.5));
    print(mixed_in(Mixed {42, 3.5}, 7.25));
}
