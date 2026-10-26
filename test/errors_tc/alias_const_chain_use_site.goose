// error: cannot assign through this path (const, or a read-only instantiation, §9.5)
// A use-site qualifier must also survive substitution.
type A = B;
type B = C;
type C = Item;
struct Item { x: i64 }
fn main() {
    var item: const A = Item { x: 1 };
    item.x = 2;
}
