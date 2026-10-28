// error: cannot assign to let x
// A field assignment still counts after generic inference.
struct Box<T> { value: T }
fn main() {
    let x: i64;
    let b = Box { value: (block { x = 2; 1 }) };
    x = 3;
    print(b.value, x);
}
