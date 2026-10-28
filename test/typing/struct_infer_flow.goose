// Generic inference must leave assignment effects to the final field check.
struct Box<T> { value: T }
struct Pair<T> { first: T, second: T }
struct WithDefault<T> { value: T, extra: i64 = 7 }

fn main() {
    let x: i64;
    let b = Box { value: (block { x = 2; 1 }) };
    print(b.value, x);

    let y: i64;
    let positional = Box { (block { y = 3; 2 }) };
    print(positional.value, y);

    let z: i64;
    let pair = Pair { first: (block { z = 4; 3 }), second: z };
    print(pair.first, pair.second, z);

    let n: i64;
    let nested = Box { value: Box { value: (block { n = 5; 4 }) } };
    print(nested.value.value, n);

    let d: i64;
    let defaults = WithDefault { value: (block { d = 6; 5 }) };
    print(defaults.value, d, defaults.extra);

    // Controls: explicit type arguments and a value checked before the literal.
    let e: i64;
    let explicit = Box<i64> { value: (block { e = 7; 6 }) };
    print(explicit.value, e);
    let f: i64;
    let field = block { f = 8; 7 };
    let bound = Box { value: field };
    print(bound.value, f);
}
