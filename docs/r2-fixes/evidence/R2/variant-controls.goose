// Generic inference must leave assignment effects to the final field check.
struct Box<T> { value: T }
struct Pair<T> { first: T, second: T }
struct WithDefault<T> { value: T, extra: i64 = 7 }

fn main() {
    // Controls: explicit type arguments and a value checked before the literal.
    let e: i64;
    let explicit = Box<i64> { value: (block { e = 7; 6 }) };
    print(explicit.value, e);
    let f: i64;
    let field = block { f = 8; 7 };
    let bound = Box { value: field };
    print(bound.value, f);
}
