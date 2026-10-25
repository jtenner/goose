recursive fn keep_first(var x: i64, n: i64) -> i64 {
    let before_basecase = 0;
    if n == 0 { return x; }
    return keep_first(x, { x += 1; n - 1 });
}
recursive fn leave_arg(n: i64) -> i64 {
    let before_basecase = 0;
    if n == 0 { return 0; }
    return 10 + leave_arg({
        if n == 1 { return 100; }
        n - 1
    });
}
fn main() {
    print(keep_first(7, 3));
    print(leave_arg(2));
    let x: f32 = 16777217.0;
    print(x as! i64);
    print((x as f64) == 16777216.0);
}
