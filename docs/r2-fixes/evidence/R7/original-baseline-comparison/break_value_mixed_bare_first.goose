// error: this construct mixes valueless and valued breaks
// A reachable valued break and a bare break must still be rejected.
fn mixed(c: bool) {
    block {
        if c { break; }
        break 3;
    };
}
fn main() { mixed(false); }
