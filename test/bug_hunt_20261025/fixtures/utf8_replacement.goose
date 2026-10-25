import std;
fn main() {
    let invalid: u8[2] = [0xC2, 0x41];
    each_utf8(invalid) { print(it); };
    let valid: u8[2] = [0xC2, 0xA2];
    each_utf8(valid) { print(it); };
}
