// Enum mode changes keep const contents readable and plain contents writable.
enum E { A { x: i64 }, B }
type Plain = E;
type Frozen = const E;

fn change<T>() {
    var e: T.. = E.A { x: 1 };
    match e { A &a => { a.x = 2; print(a.x); }, B => {} }
}

fn read<T>() {
    var e: T.. = E.A { x: 3 };
    match e { A &a => { print(a.x); }, B => {} }
    // Const contents do not prevent replacement of the whole variable.
    e = E.A { x: 4 };
    match e { A &a => { print(a.x); }, B => {} }
}

fn main() {
    var scalar: i64 = 1;
    scalar = 2;
    print(scalar);
    var direct: E.. = E.A { x: 1 };
    match direct { A &a => { a.x = 2; print(a.x); }, B => {} }
    var alias: Plain.. = E.A { x: 1 };
    match alias { A &a => { a.x = 2; print(a.x); }, B => {} }
    change<E>();
    change<E..>();
    var frozen: Frozen.. = E.A { x: 3 };
    match frozen { A &a => { print(a.x); }, B => {} }
    frozen = E.A { x: 4 };
    match frozen { A &a => { print(a.x); }, B => {} }
    read<const E>();
    read<const E..>();
}
