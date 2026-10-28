// error: cannot assign to let x
// Two real field assignments must not be hidden by the inference pass.
struct Pair<T> { first: T, second: T }
fn main() {
    let x: i64;
    let p = Pair { first: (block { x = 2; 1 }), second: (block { x = 3; 2 }) };
    print(p.first, x);
}
