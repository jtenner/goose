fn select_right(x: i32, y: i32) -> i32 {
    if x < y { x; }
    return y;
}
fn main() {
    var x: i32 = 1;
    for i in 1 {
        x = select_right(select_right(x, 2), 3);
    }
    print(x);
}
