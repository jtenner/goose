import std;

fn fixed(v: f64, decimals: i64) {
    var out: u8[>..] = [];
    format_flt(out, v, decimals);
    print(out);
}

fn main() {
    let x: f64 = 4503599627370497.0;
    print(x as! i64);
    print((x + 0.5) as! i64);
    fixed(x, 0);
    fixed(4503599627370496.0, 0);
    fixed(4503599627370498.0, 0);
    fixed(-4503599627370497.0, 0);
    fixed(3.5, 0);
    fixed(0.005, 2);
}
