type A = B;
type B = const C;
type C = Item;
struct Item { x: i64 }
fn main() { var item: A = Item { x: 1 }; item.x = 2; print(item.x); }
