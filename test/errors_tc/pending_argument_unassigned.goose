// error: variable x may be used before it is assigned
fn main() {
    var out = [];
    let x: i64;
    out.push((block { let y = x; x = 2; y }));
}
