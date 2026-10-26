struct Item { x: i64 }
type C = Item;
type B = const C;
type A = B;
fn main() { var item: A = Item { x: 1 }; item.x = 2; print(item.x); }
