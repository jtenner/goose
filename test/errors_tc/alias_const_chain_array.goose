// error: cannot assign through this path (const, or a read-only instantiation, §9.5)
// The qualifier applies to the final array, not only nominal types.
type A = B;
type B = const C;
type C = i64[2];
fn main() {
    var items: A = [1, 2];
    items[0] = 3;
}
