import std;
fn main() {
    var out: u8[>..] = [];
    format_flt(out, 4503599627370497.0, 0);
    print(out);
}
