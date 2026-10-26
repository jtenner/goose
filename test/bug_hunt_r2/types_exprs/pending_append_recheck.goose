fn main() {
    var out = [];
    let x: i64;
    out.append((block { x = 2; [1] }));
    print(out, x);
}
