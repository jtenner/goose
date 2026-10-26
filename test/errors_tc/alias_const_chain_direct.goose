// error: cannot assign through this path (const, or a read-only instantiation, §9.5)
// Direct use of the qualified intermediate alias remains read-only.
type A = B;
type B = const C;
type C = Item;
struct Item { x: i64 }
fn main() {
    var item: B = Item { x: 1 };
    item.x = 2;
}
