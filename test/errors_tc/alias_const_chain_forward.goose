// error: cannot assign through this path (const, or a read-only instantiation, §9.5)
// An intermediate const qualifier must survive forward alias resolution.
type A = B;
type B = const C;
type C = Item;
struct Item { x: i64 }
fn main() {
    var item: A = Item { x: 1 };
    item.x = 2;
}
