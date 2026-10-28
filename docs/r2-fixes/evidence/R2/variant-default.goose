// Generic inference must leave assignment effects to the final field check.
struct Box<T> { value: T }
struct Pair<T> { first: T, second: T }
struct WithDefault<T> { value: T, extra: i64 = 7 }

fn main() {
    let d: i64;
    let defaults = WithDefault { value: (block { d = 6; 5 }) };
    print(defaults.value, d, defaults.extra);
}
