// Generic inference must leave assignment effects to the final field check.
struct Box<T> { value: T }
struct Pair<T> { first: T, second: T }
struct WithDefault<T> { value: T, extra: i64 = 7 }

fn main() {
    let z: i64;
    let pair = Pair { first: (block { z = 4; 3 }), second: z };
    print(pair.first, pair.second, z);
}
