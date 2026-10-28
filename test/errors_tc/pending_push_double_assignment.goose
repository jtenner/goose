// error: cannot assign to let x
fn main() {
    var out = [];
    let x: i64;
    out.push((block { x = 2; x = 3; 1 }));
}
