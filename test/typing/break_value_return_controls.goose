// Direct returns and reachable scalar breaks retain their usual behavior.
fn direct_loop() -> i64 {
    loop { return 7; };
    unknown();
}
fn direct_block() -> i64 {
    block { return 7; };
    unknown();
}
fn main() {
    print(direct_loop());
    print(direct_block());
    print(loop { break 3; });
    print(block { break 5; });
}
