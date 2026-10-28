// Generic inference must leave assignment effects to the final field check.
struct Box<T> { value: T }
struct Pair<T> { first: T, second: T }
struct WithDefault<T> { value: T, extra: i64 = 7 }

fn main() {
    let n: i64;
    let nested = Box { value: Box { value: (block { n = 5; 4 }) } };
    print(nested.value.value, n);
}
