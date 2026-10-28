// Generic inference must leave assignment effects to the final field check.
struct Box<T> { value: T }
struct Pair<T> { first: T, second: T }
struct WithDefault<T> { value: T, extra: i64 = 7 }

fn main() {
    let x: i64;
    let b = Box { value: (block { x = 2; 1 }) };
    print(b.value, x);
}
