type A = B;
type B = const C;
type C = Item;
struct Item { x: i64 }
fn main() { var item: B = Item { x: 1 }; item.x = 2; print(item.x); }
