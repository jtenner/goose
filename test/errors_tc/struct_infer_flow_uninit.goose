// error: variable x may be used before it is assigned
// A later field cannot initialize a value read by an earlier field.
struct Pair<T> { first: T, second: T }
fn main() {
    let x: i64;
    let p = Pair { first: x, second: (block { x = 2; 1 }) };
    print(p.first, x);
}
