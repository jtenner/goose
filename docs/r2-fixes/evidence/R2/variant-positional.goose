// Generic inference must leave assignment effects to the final field check.
struct Box<T> { value: T }
struct Pair<T> { first: T, second: T }
struct WithDefault<T> { value: T, extra: i64 = 7 }

fn main() {
    let y: i64;
    let positional = Box { (block { y = 3; 2 }) };
    print(positional.value, y);
}
