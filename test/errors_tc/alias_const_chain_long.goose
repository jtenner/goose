// error: cannot assign through this path (const, or a read-only instantiation, §9.5)
// Const must survive multiple links on both sides of the qualified alias.
type A = B;
type B = C;
type C = const D;
type D = E;
type E = Item;
struct Item { x: i64 }
fn main() {
    var item: A = Item { x: 1 };
    item.x = 2;
}
