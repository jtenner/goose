fn main() {
    let x: f32 = 16777217.0;
    print(x as! i64);
    print((x as f64) == 16777216.0);

    var stored: f32 = 16777217.0;
    stored += 0.0;
    print(stored as! i64);
    print((stored as f64) == 16777216.0);

    let wide: f64 = 16777217.0;
    print(wide as! i64);
    print(wide == 16777217.0);
}
