// error: cannot assign through this path (const, or a read-only instantiation, §9.5)
enum E { A { x: i64 }, B }
type Plain = E;
fn main() {
    var e: const Plain.. = E.A { x: 1 };
    match e { A &a => { a.x = 2; print(a.x); }, B => {} }
}
