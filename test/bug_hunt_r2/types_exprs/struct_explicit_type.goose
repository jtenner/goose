struct Box<T> { value: T }
fn main() {
    let x: i64;
    let b = Box<i64> { value: (block { x = 2; 1 }) };
    print(b.value, x);
}
