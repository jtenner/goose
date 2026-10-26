// error: cannot assign through this path (const, or a read-only instantiation, §9.5)
// Declaration order must not change writability.
struct Item { x: i64 }
type C = Item;
type B = const C;
type A = B;
fn main() {
    var item: A = Item { x: 1 };
    item.x = 2;
}
