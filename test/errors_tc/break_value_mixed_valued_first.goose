// error: this construct mixes valueless and valued breaks
// A reachable valued break and a bare break must still be rejected.
fn mixed(c: bool) {
    block {
        if c { break 3; }
        break;
    };
}
fn main() { mixed(false); }
