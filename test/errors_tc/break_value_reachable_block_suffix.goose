// error: unknown function: unknown
// An ordinary break leaves its suffix reachable and subject to checking.
fn main() {
    block { break 3; };
    unknown();
}
