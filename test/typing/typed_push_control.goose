fn main() {
    var out: i64[>..] = [];
    let x: i64;
    out.push((block { x = 2; 1 }));
    print(out, x);
}
