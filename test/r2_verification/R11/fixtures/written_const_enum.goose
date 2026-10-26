enum E { A { x: i64 }, B }
type Frozen = const E;
fn main() {
    var e: const E.. = E.A { x: 1 };
    match e { A &a => { a.x = 2; print(a.x); }, B => { } }
}
