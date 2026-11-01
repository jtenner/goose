struct Mixed { x: i64, y: f64 }
struct Reverse { x: f64, y: i64 }
extern "/tmp/goose-r2-tinycc/libmixed.so" {
    fn scalar_i(x: i64) -> i32;
    fn scalar_f(x: f64) -> i32;
    fn mixed_in(m: Mixed, tail: f64) -> i32;
    fn mixed_out() -> Mixed;
    fn reverse_in(m: Reverse) -> i32;
    fn reverse_out() -> Reverse;
    fn mixed_after_5(a: i64, b: i64, c: i64, d: i64, e: i64,
                     m: Mixed, tail: f64) -> i32;
    fn mixed_after_6(a: i64, b: i64, c: i64, d: i64, e: i64, f: i64,
                     m: Mixed, tail: f64) -> i32;
    fn mixed_after_8f(a: f64, b: f64, c: f64, d: f64, e: f64, f: f64,
                      g: f64, h: f64, m: Mixed, tail: i64) -> i32;
}
fn main() {
    print(scalar_i(42));
    print(scalar_f(3.5));
    print(mixed_in(Mixed {42, 3.5}, 7.25));
    let m = mixed_out();
    print(m.x == 42);
    print(m.y == 3.5);
}
