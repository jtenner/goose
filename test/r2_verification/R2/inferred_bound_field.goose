struct Box<T> { value: T }
fn main() {
    let x: i64;
    let value = (block { x = 2; 1 });
    let b = Box { value: value };
    print(b.value, x);
}
